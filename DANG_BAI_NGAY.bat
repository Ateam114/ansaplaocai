@echo off
chcp 65001 >nul
cd /d "D:\02_Video_Nội dung _ Content _ 视频内容\AN_SAP_YEN_BAI"
python 00_Automation\auto_watch_youtube.py
python 00_Automation\update_biolink.py
pause
