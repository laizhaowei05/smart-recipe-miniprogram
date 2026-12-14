param(
    [string]$Path = $(if ($env:MEASURE_DOC) { $env:MEASURE_DOC } else { "基于YOLOv8与多模态输入的智能菜谱小程序设计与实现.docx" }),
    [string]$Out = $(if ($env:MEASURE_OUT) { $env:MEASURE_OUT } else { "measure_pages.tsv" })
)

$ErrorActionPreference = "Stop"
$full = (Resolve-Path $Path).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($full, $false, $true)   # ReadOnly
    $doc.Repaginate()
    $sb = New-Object System.Text.StringBuilder
    $pages = $doc.ComputeStatistics(2)      # wdStatisticPages
    $chars = $doc.ComputeStatistics(3)      # wdStatisticCharacters
    $paras = $doc.Paragraphs
    $total = $paras.Count
    for ($i = 1; $i -le $total; $i++) {
        $p = $paras.Item($i)
        $txt = $p.Range.Text
        if ($null -eq $txt) { continue }
        $txt = $txt -replace "[`r`n`a`t]", ""
        if ($txt.Trim().Length -eq 0) { continue }
        $page = $p.Range.Information(3)     # wdActiveEndPageNumber
        $style = $p.Style.NameLocal
        [void]$sb.AppendLine("$page`t$style`t$txt")
    }
    [System.IO.File]::WriteAllText((Join-Path (Get-Location) $Out), $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
    Write-Output "PAGES=$pages CHARS=$chars PARAS=$total"
    $doc.Close($false)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
