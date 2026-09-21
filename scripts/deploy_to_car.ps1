# 把本项目（不含 4.7GB 参考资料与 .venv）同步到小车。
# 用法：
#   .\scripts\deploy_to_car.ps1                 # 默认目标 ssh 别名 car
#   .\scripts\deploy_to_car.ps1 -Target HwHiAiUser@192.168.1.11
param(
    [string]$Target = "car",
    [string]$Remote = "~/course_work"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location -LiteralPath $root

$items = @(
    "AGENTS.md", "requirements.txt",
    "car", "tools", "scripts", "tests", "docs"
) | Where-Object { Test-Path -LiteralPath $_ }

$tmp = Join-Path $env:TEMP "course_work_deploy.zip"
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }

Write-Host "打包: $($items -join ', ')"
Compress-Archive -Path $items -DestinationPath $tmp -Force

Write-Host "上传到 ${Target}:~/course_work_deploy.zip"
scp "$tmp" "${Target}:~/course_work_deploy.zip"

Write-Host "远端解压到 $Remote"
ssh $Target "mkdir -p $Remote && python3 -m zipfile -e ~/course_work_deploy.zip $Remote/ && rm ~/course_work_deploy.zip && echo 'OK -> $Remote'"

Write-Host "完成。可在车上运行: cd $Remote && python3 scripts/oncar_check.py --port /dev/myserial"
