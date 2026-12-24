# Script cài đặt tự động toàn bộ hệ thống Yên Bái Ăn Gì trên Windows VPS
$ProjectDir = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectDir

Write-Host "1. Đang cài đặt thư viện Python..." -ForegroundColor Cyan
pip install -r 00_Automation\requirements.txt

Write-Host "2. Đang cài đặt lịch tự động đăng bài (06:30, 11:00, 17:30)..." -ForegroundColor Cyan
$uploadAction = New-ScheduledTaskAction -Execute "python" -Argument "00_Automation\auto_watch_youtube.py" -WorkingDirectory $ProjectDir
foreach ($t in @("06:30", "11:00", "17:30")) {
    $name = "AnSapYenBai_" + ($t -replace ":", "")
    $trigger = New-ScheduledTaskTrigger -Daily -At $t
    Register-ScheduledTask -TaskName $name -Action $uploadAction -Trigger $trigger -Force | Out-Null
}

Write-Host "3. Đang cài đặt lịch báo cáo Telegram (22:00)..." -ForegroundColor Cyan
$reportAction = New-ScheduledTaskAction -Execute "python" -Argument "00_Automation\thong_ke_kenh.py" -WorkingDirectory $ProjectDir
$reportTrigger = New-ScheduledTaskTrigger -Daily -At "22:00"
Register-ScheduledTask -TaskName "AnSapYenBai_BaoCao_2200" -Action $reportAction -Trigger $reportTrigger -Force | Out-Null

Write-Host "4. Đang cài đặt lịch kiểm tra Inbox/Comment (mỗi 2 phút)..." -ForegroundColor Cyan
$fbAction = New-ScheduledTaskAction -Execute "python" -Argument "00_Automation\check_fb_inbox.py" -WorkingDirectory $ProjectDir
$fbTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 2)
Register-ScheduledTask -TaskName "AnSapYenBai_CheckFB" -Action $fbAction -Trigger $fbTrigger -Force | Out-Null

Write-Host "`nHOÀN TẤT CÀI ĐẶT VPS 24/7!" -ForegroundColor Green
