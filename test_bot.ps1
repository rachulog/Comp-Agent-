# Test the bot flow
Write-Host "Step 1: Search for milk" -ForegroundColor Green
$body1 = @{message="milk"; context=@{}} | ConvertTo-Json
$response1 = Invoke-WebRequest -Uri "http://localhost:8000/chat" -Method POST -ContentType "application/json" -Body $body1 -UseBasicParsing | Select-Object -ExpandProperty Content | ConvertFrom-Json
$context1 = $response1.context
Write-Host "Bot asks: $(($response1.reply -replace '<[^>]*>', '') | Select-String 'Type\?' | Out-String)" -ForegroundColor Cyan
Write-Host ""

Write-Host "Step 2: Answer milk type = whole" -ForegroundColor Green
$body2 = @{message="whole"; context=$context1} | ConvertTo-Json -Depth 10
$response2 = Invoke-WebRequest -Uri "http://localhost:8000/chat" -Method POST -ContentType "application/json" -Body $body2 -UseBasicParsing | Select-Object -ExpandProperty Content | ConvertFrom-Json
$context2 = $response2.context
Write-Host "Bot asks: $(($response2.reply -replace '<[^>]*>', '') | Out-String)" -ForegroundColor Cyan
Write-Host ""

Write-Host "Step 3: Answer milk size = 1l" -ForegroundColor Green
$body3 = @{message="1l"; context=$context2} | ConvertTo-Json -Depth 10
$response3 = Invoke-WebRequest -Uri "http://localhost:8000/chat" -Method POST -ContentType "application/json" -Body $body3 -UseBasicParsing | Select-Object -ExpandProperty Content | ConvertFrom-Json
Write-Host "Bot response (pricing or error):" -ForegroundColor Cyan
Write-Host "$($response3.reply -replace '<[^>]*>', '')" -ForegroundColor Yellow
