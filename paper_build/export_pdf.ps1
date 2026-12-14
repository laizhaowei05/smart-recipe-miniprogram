param(
    [string]$Path = $(if ($env:EXPORT_DOC) { $env:EXPORT_DOC } else { "基于YOLOv8与多模态输入的智能菜谱小程序设计与实现.docx" }),
    [string]$Out = $(if ($env:EXPORT_PDF) { $env:EXPORT_PDF } else { "preview.pdf" })
)

$ErrorActionPreference = "Stop"
$full = (Resolve-Path $Path).Path
$outFull = Join-Path (Get-Location) $Out

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($full, $false, $true)
    # 更新域（页码）并分页
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    # wdExportFormatPDF = 17
    $doc.ExportAsFixedFormat($outFull, 17, $false, 0, 0, 0, 0, 0, $true)
    $pages = $doc.ComputeStatistics(2)
    $chars = $doc.ComputeStatistics(3)
    Write-Output "EXPORTED=$outFull PAGES=$pages CHARS=$chars"
    $doc.Close($false)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
