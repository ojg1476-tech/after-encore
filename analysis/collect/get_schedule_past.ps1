# 올림픽공원 공식 일정(공연·행사) 2025년 1월~2026년 11월치를 받아요. 혼잡 예측 검증용. 인증키 필요 없음.
$ErrorActionPreference = "Continue"
$d = Join-Path $PSScriptRoot "api"
New-Item -ItemType Directory -Force -Path $d | Out-Null
$url = "https://www.ksponco.or.kr/olympicpark/eventInfo/eventInfoListAjax.es"
$ref = "https://www.ksponco.or.kr/olympicpark/eventInfo/eventInfoList?mid=a20301010100"
$t = Get-Date "2025-01-01"
for ($i = 0; $i -lt 23; $i++) {
  $ym = $t.AddMonths($i).ToString("yyyyMM")
  $body = '{"nowYM":"' + $ym + '","plcCd":""}'
  try {
    $r = Invoke-WebRequest -UseBasicParsing -Method Post -Uri $url -Body ([Text.Encoding]::UTF8.GetBytes($body)) -ContentType "application/json;charset=UTF-8" -Headers @{Referer=$ref}
    $out = Join-Path $d ("schedule_" + $ym + ".json")
    [IO.File]::WriteAllBytes($out, $r.RawContentStream.ToArray())
    Write-Host "OK $ym" $r.RawContentLength "bytes"
  } catch { Write-Host "fail $ym" $_.Exception.Message }
  Start-Sleep -Milliseconds 600
}
Write-Host "done"
