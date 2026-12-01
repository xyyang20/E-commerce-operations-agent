param(
    [string]$Base = 'http://127.0.0.1:18731',
    [string]$Label = 'initial',
    [int]$First = 1,
    [int]$Last = 57,
    [string]$CaseNumbers,
    [string]$OutputRoot = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$output = Join-Path $OutputRoot $Label
New-Item -ItemType Directory -Path $output -Force | Out-Null
$source = Join-Path $repo 'tests/ask_agent_natural_language_query_test_cases.md'
$original = Join-Path $repo 'tests/ask_agent_natural_language_query_tests.md'
$specInputs = [regex]::Matches([IO.File]::ReadAllText($source), '(?m)^### (ASK-\d{2})[^\r\n]*\r?\n\s*\*\*Test Input\*\*\r?\n\s*> ([^\r\n]*)')
$originalInputs = [regex]::Matches([IO.File]::ReadAllText($original), '(?m)^(\d+)\. ([^\r\n]*)')
if ($specInputs.Count -ne 57 -or $originalInputs.Count -ne 57) { throw 'Unexpected question count' }
for ($i = 0; $i -lt 57; $i++) {
    if ($specInputs[$i].Groups[2].Value -cne $originalInputs[$i].Groups[2].Value) { throw "The input lists differ at case $($i + 1)" }
}
$selectedCases = if ($CaseNumbers) { @($CaseNumbers.Split(',') | ForEach-Object { [int]$_ }) } else { @($First..$Last) }
if (@($selectedCases | Where-Object { $_ -lt 1 -or $_ -gt 57 }).Count) { throw 'Case numbers must be in 1..57' }

$profileDir = Join-Path $repo "runtime/acceptance-browser/$Label-$PID"
New-Item -ItemType Directory -Path $profileDir -Force | Out-Null
$browserPath = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
$chrome = Start-Process -FilePath $browserPath -ArgumentList @('--headless=new', '--remote-debugging-port=0', '--remote-allow-origins=*', "--user-data-dir=`"$profileDir`"", '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--window-size=1440,960', 'about:blank') -WindowStyle Hidden -PassThru
$portFile = Join-Path $profileDir 'DevToolsActivePort'
$socket = [Net.WebSockets.ClientWebSocket]::new()
$socket.Options.Proxy = [Net.GlobalProxySelection]::GetEmptyWebProxy()
$script:sequence = 0
$script:events = [Collections.Generic.List[object]]::new()
$utf8 = [Text.UTF8Encoding]::new($false)

function Save-Json($Path, $Value) {
    [IO.File]::WriteAllText($Path, (ConvertTo-Json -InputObject $Value -Depth 95), $utf8)
}

function Receive-Event($TimeoutMs = 30000) {
    $buffer = [byte[]]::new(65536)
    $message = [IO.MemoryStream]::new()
    $cancellation = [Threading.CancellationTokenSource]::new($TimeoutMs)
    try {
        do {
            try { $piece = $socket.ReceiveAsync([ArraySegment[byte]]::new($buffer), $cancellation.Token).GetAwaiter().GetResult() }
            catch { throw $_.Exception.ToString() }
            if ($piece.MessageType -eq 'Close') { throw 'Browser debugging socket closed' }
            $message.Write($buffer, 0, $piece.Count)
        } until ($piece.EndOfMessage)
        return ($utf8.GetString($message.ToArray()) | ConvertFrom-Json)
    } finally {
        $message.Dispose()
        $cancellation.Dispose()
    }
}

function Send-Cdp($Method, $Parameters = @{}) {
    $id = ++$script:sequence
    $bytes = $utf8.GetBytes((ConvertTo-Json -Compress -Depth 30 -InputObject @{id=$id; method=$Method; params=$Parameters}))
    $socket.SendAsync([ArraySegment[byte]]::new($bytes), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).GetAwaiter().GetResult() | Out-Null
    while ($true) {
        try { $message = Receive-Event } catch { throw "$Method failed: $($_.Exception.Message)" }
        if ($message.id -eq $id) {
            if ($message.error) { throw ($message.error | ConvertTo-Json -Compress) }
            return $message.result
        }
        $script:events.Add($message)
    }
}

function Browser-Eval($Expression) {
    $data = Send-Cdp 'Runtime.evaluate' @{expression=$Expression;returnByValue=$true;awaitPromise=$true}
    if ($data.exceptionDetails) { throw ($data.exceptionDetails | ConvertTo-Json -Depth 20 -Compress) }
    return $data.result.value
}

function Await-Dom($Expression, $Seconds = 20) {
    $limitAt = (Get-Date).AddSeconds($Seconds)
    do {
        $value = Browser-Eval $Expression
        if ($value) { return $value }
        Start-Sleep -Milliseconds 75
    } while ((Get-Date) -lt $limitAt)
    throw "Timed out waiting for workbench: $Expression"
}

function Save-Screenshot($Name) {
    $imageData = Send-Cdp 'Page.captureScreenshot' @{format='png'}
    [IO.File]::WriteAllBytes((Join-Path $output $Name), [Convert]::FromBase64String($imageData.data))
}

try {
    for ($i = 0; $i -lt 120 -and !(Test-Path -LiteralPath $portFile); $i++) { Start-Sleep -Milliseconds 125 }
    if (!(Test-Path -LiteralPath $portFile)) { throw 'Headless Chrome did not start its local debugging port' }
    $devToolsPort = (Get-Content -LiteralPath $portFile)[0]
    $pages = Invoke-RestMethod "http://127.0.0.1:$devToolsPort/json/list"
    $tab = @($pages | Where-Object type -eq 'page')[0]
    try { $socket.ConnectAsync([uri]$tab.webSocketDebuggerUrl, [Threading.CancellationToken]::None).GetAwaiter().GetResult() | Out-Null }
    catch { throw "Chrome WebSocket $($tab.webSocketDebuggerUrl) failed: $($_.Exception.ToString())" }
    Send-Cdp 'Network.enable' | Out-Null
    Send-Cdp 'Runtime.enable' | Out-Null
    Send-Cdp 'Page.enable' | Out-Null
    Send-Cdp 'Page.navigate' @{url="$Base/#ask"} | Out-Null
    Await-Dom "location.hash === '#ask' && document.querySelector('textarea#question') && document.body.innerText.includes('Ask the agent')" | Out-Null
    $config = Invoke-RestMethod "$Base/api/config/status"
    if (!$config.configured -or $config.mode -ne 'model') { throw 'Workbench did not confirm configured model mode' }
    Save-Json (Join-Path $output 'session.json') ([ordered]@{url="$Base/#ask"; config=$config; browser=$tab.type; browser_user_agent=(Browser-Eval 'navigator.userAgent'); case_file_sha256=(Get-FileHash $source).Hash; source_question_file_sha256=(Get-FileHash $original).Hash; cases=$selectedCases})
    foreach ($i in $selectedCases) {
        $caseId = $specInputs[$i-1].Groups[1].Value
        $question = $specInputs[$i-1].Groups[2].Value
        $file = Join-Path $output "$caseId.json"
        if (Test-Path -LiteralPath $file) { throw "Attempt already exists: $file" }
        $run = [ordered]@{id=$caseId; original_input=$question; started_utc=[DateTimeOffset]::UtcNow.ToString('o'); browser_url="$Base/#ask"}
        $requestId = $null
        try {
            Await-Dom "!document.querySelector('#question').disabled" | Out-Null
            $run.form = Browser-Eval "({dates:Array.from(document.querySelectorAll('.question-form input[type=date]'),el=>el.value),language:document.querySelector('.question-form select').value,custom:!document.querySelector('.question-form .skill-sheet')})"
            if (!$run.form.custom -or $run.form.language -ne 'en' -or ($run.form.dates -join '') -ne '') { throw 'Unexpected composer controls' }
            Browser-Eval "document.querySelector('#question').focus(); document.querySelector('#question').select(); true" | Out-Null
            Send-Cdp 'Input.insertText' @{text=$question} | Out-Null
            $run.textarea_exact = (Browser-Eval "document.querySelector('#question').value") -ceq $question
            if (!$run.textarea_exact) { throw 'Composer text differs from exact input' }
            $script:events.Clear()
            $captureIndex = 0
            Browser-Eval "document.querySelector('.question-form button.primary').click(); true" | Out-Null
            $complete = $false
            $deadline = (Get-Date).AddSeconds(200)
            $runtimeErrors = [Collections.Generic.List[object]]::new()
            while (!$complete) {
                if ($captureIndex -ge $script:events.Count) { $script:events.Add((Receive-Event ([Math]::Max(1000, ($deadline - (Get-Date)).TotalMilliseconds)))) }
                $event = $script:events[$captureIndex]
                $captureIndex++
                $params = $event.params
                if ($event.method -eq 'Runtime.exceptionThrown') { $runtimeErrors.Add($params.exceptionDetails) }
                if ($event.method -eq 'Network.requestWillBeSent' -and $params.request.url -eq "$Base/api/query" -and $params.request.method -eq 'POST') {
                    $requestId = $params.requestId
                    $run.browser_request = $params.request.postData | ConvertFrom-Json
                    $run.browser_request_exact = $run.browser_request.question -ceq $question -and $run.browser_request.language -eq 'en' -and @($run.browser_request.PSObject.Properties.Name).Count -eq 2
                }
                if ($requestId -and $params.requestId -eq $requestId) {
                    if ($event.method -eq 'Network.responseReceived') {
                        $run.http_status = $params.response.status
                        $run.response_mime_type = $params.response.mimeType
                    } elseif ($event.method -eq 'Network.loadingFinished') { $complete = $true }
                    elseif ($event.method -eq 'Network.loadingFailed') { throw "Browser network failure: $($params.errorText)" }
                }
                if (!$complete -and (Get-Date) -gt $deadline) { throw 'Timed out awaiting /api/query completion' }
            }
            $body = Send-Cdp 'Network.getResponseBody' @{requestId=$requestId}
            $rawText = if ($body.base64Encoded) { $utf8.GetString([Convert]::FromBase64String($body.body)) } else { $body.body }
            [IO.File]::WriteAllText((Join-Path $output "$caseId.response.json"), $rawText, $utf8)
            try { $run.response = $rawText | ConvertFrom-Json } catch { $run.response_parse_error = $_.Exception.Message }
            $run.runtime_errors = $runtimeErrors.ToArray()
            $capture = @'
(() => {const panel=document.querySelector('[aria-label="Analysis result"]'); const error=document.querySelector('.question-form [role="alert"]'); if (!panel && !error) return null; if (!panel) return {form_error:error.innerText}; const text=(s)=>Array.from(panel.querySelectorAll(s),x=>x.innerText || x.textContent); const tables=Array.from(panel.querySelectorAll('table'),t=>({caption:t.caption?.textContent,head:Array.from(t.querySelectorAll('th'),x=>x.innerText),rows:Array.from(t.querySelectorAll('tbody tr'),r=>Array.from(r.cells,c=>c.innerText))})); const chart=Array.from(panel.querySelectorAll('.trend,.bars'),c=>({kind:c.className,unit:c.querySelector('.axis-unit')?.innerText||null,label:c.querySelector('svg[role=img]')?.getAttribute('aria-label')||null,ticks:Array.from(c.querySelectorAll('svg text'),e=>e.textContent),points:c.querySelector('polyline')?.getAttribute('points')||null,bars:Array.from(c.querySelectorAll('li'),li=>({label:li.querySelector('.category')?.innerText||null,value:li.querySelector('strong')?.innerText||null}))}));return {status:text('.meta-line'),answer:text('.answer'),notes:text('.reading-notes li'),chart,tables,visible:panel.innerText}})()
'@
            $run.ui = Await-Dom $capture
            $run.chart_tooltips = @{}
            for ($chartIndex=0; $chartIndex -lt $run.ui.chart.Count; $chartIndex++) {
                if ($run.ui.chart[$chartIndex].kind -ne 'trend') { continue }
                $chartElement = "document.querySelectorAll('.result-panel .trend,.result-panel .bars')[$chartIndex]"
                Browser-Eval "$chartElement.querySelector('svg[role=img]').focus(); true" | Out-Null
                $trend = @()
                for ($p=0; $p -lt $run.response.table.Count; $p++) {
                    if ($p -gt 0) {
                        Send-Cdp 'Input.dispatchKeyEvent' @{type='keyDown'; key='ArrowRight';code='ArrowRight';windowsVirtualKeyCode=39} | Out-Null
                        Send-Cdp 'Input.dispatchKeyEvent' @{type='keyUp';key='ArrowRight';code='ArrowRight';windowsVirtualKeyCode=39} | Out-Null
                    }
                    $trend += (Browser-Eval "$chartElement.querySelector('.chart-tip')?.innerText || null")
                }
                $run.chart_tooltips["$chartIndex"] = $trend
            }
            if ($i -in @(1,6,9,35,54,55,56,57)) { Save-Screenshot "$caseId.png" }
            if ($run.ui.chart.Count -gt 0) {
                Browser-Eval "Array.from(document.querySelectorAll('.result-panel button')).find(b=>b.innerText === 'Table')?.click(); true" | Out-Null
                $run.ui_table = Browser-Eval $capture
            }
            if ($run.response.request_id) {
                $run.request_id = $run.response.request_id
                $record = Invoke-WebRequest -UseBasicParsing "$Base/api/runs/$($run.request_id)"
                $run.history_http_status = $record.StatusCode
                $recordBytes = $record.RawContentStream.ToArray()
                [IO.File]::WriteAllBytes((Join-Path $output "$caseId.history.json"), $recordBytes)
                $run.history_exact_response = $utf8.GetString($recordBytes) -ceq $rawText
                $run.ui_evidence = Browser-Eval "(()=>{const p=document.querySelector('.result-panel'); if(!p) return null;const fold=(root,name)=>Array.from(root?.querySelectorAll('summary')||[]).find(s=>s.textContent.trim()===name)?.parentElement;const outer=fold(p,'Query evidence and SQL');if(outer) outer.open=true;const inner=fold(outer,'Metrics, filters, and execution details');if(inner)inner.open=true;return {sql:outer?.querySelector('.sql pre')?.innerText||null,details:outer?.innerText||null}})()"
            }
        } catch {
            $run.harness_error = $_.Exception.Message
            $run.harness_line = $_.InvocationInfo.ScriptLineNumber
        } finally {
            $run.finished_utc = [DateTimeOffset]::UtcNow.ToString('o')
            Save-Json $file $run
            Write-Output ("{0} request={1} http={2} status={3} error={4} harness={5}" -f $caseId,$run.request_id,$run.http_status,$run.response.status,$run.response.evidence.error_code,$run.harness_error)
        }
        if ($socket.State -ne 'Open') { throw 'Browser socket disconnected; remaining questions were not submitted' }
    }
} finally {
    $socket.Dispose()
    if (!$chrome.HasExited) { Stop-Process -Id $chrome.Id }
}
