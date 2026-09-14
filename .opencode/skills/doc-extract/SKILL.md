---
name: doc-extract
description: 在本机（Windows PowerShell，无 Python、无 7z、COM 不可用）从老式 .doc、.pptx、.rar 中提取文本与文件清单的兜底方法。当需要读取课程大纲 .doc、14班要求 .pptx、source_code.rar，或任何 Office/OpenXML/压缩包文件时使用。Use when 用户要求读取或重新提取这些文档内容。
---

# 文档提取（doc-extract）

本机约束：无 Python（`python` 是商店占位符）、无 7z/unrar；Word/WPS 的 COM 自动化
会挂死或报 80080005，**不要尝试 COM**。

## .pptx（OpenXML = zip）

```powershell
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::OpenRead("14班要求.pptx")
$zip.Entries | Where-Object { $_.FullName -like "ppt/slides/slide*.xml" } | ForEach-Object {
  $sr = New-Object System.IO.StreamReader($_.Open())
  $xml = $sr.ReadToEnd(); $sr.Close()
  # 去标签，保留 a:t 文本
  $text = [regex]::Replace($xml, '<[^>]+>', "`n")
  "===== $($_.FullName) =====`n$text"
}
$zip.Dispose()
```

## 老式 .doc（OLE2 二进制）

Word 段落文本以 UTF-16LE 存储在 WordDocument 流中，兜底方案：整体按 UTF-16LE 解码后
抽取 CJK/ASCII 可打印区间。已成功用于本仓库大纲：

```powershell
$bytes = [System.IO.File]::ReadAllBytes("1 智能机器人课程设计教学大纲V3.2教学评估(1).doc")
$text = [System.Text.Encoding]::Unicode.GetString($bytes)
# 保留可打印字符，其余替换为换行，再压缩空行
```

产物示例：`.codex_tmp_syllabus.txt`、`.codex_tmp_class14.txt`（已在仓库根，
若无删除必要请保留，它们是"权威依据"的纯文本快照）。

## .rar / 压缩包

Windows 自带 `tar` 可读 rar 内容（无需安装）：

```powershell
tar -tf <file.rar>      # 列清单
tar -xf <file.rar>      # 解压
```

已验证：`课程设计-小车\课程设计-小车\16、程序源码汇总\source_code.rar`。

## 提取后

- 大文件提取结果写入 `.codex_tmp_<名>.txt` 放仓库根，正文引用它而非反复重提。
- 提取内容属"权威依据快照"，改动原始 doc/pptx 后需重新提取。
