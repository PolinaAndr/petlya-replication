@echo off
set "PETLYA_RELEASE_OUT=C:\petlya\release"
set "PETLYA_ACCESS_TOKEN=<ЗАМЕНИТЬ_НА_ТОКЕН>"
set "PETLYA_BIND=0.0.0.0"
set "PETLYA_PORT=8443"
python windows_release_server.py
