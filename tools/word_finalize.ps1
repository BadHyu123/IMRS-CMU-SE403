# Hoàn thiện tài liệu bằng Word rồi xuất .pdf cùng tên.
#   .docx: cập nhật mọi field (TOC, SEQ, PAGE), lưu lại.
#   .html: nhúng ảnh, đặt khổ A4, chèn mục lục tại TOCPLACEHOLDER, đánh số trang, lưu thành .docx cùng tên.
# Dùng: powershell -File tools/word_finalize.ps1 <file1> [file2 ...]
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Files)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    foreach ($f in $Files) {
        $path = (Resolve-Path $f).Path
        $doc = $word.Documents.Open($path)
        if ($path.EndsWith(".html")) {
            $doc.ActiveWindow.View.Type = 3  # print layout
            foreach ($s in @($doc.InlineShapes)) {
                if ($s.LinkFormat) { $s.LinkFormat.SavePictureWithDocument = $true; $s.LinkFormat.BreakLink() }
            }
            $ps = $doc.PageSetup
            $ps.PageWidth = $word.CentimetersToPoints(21); $ps.PageHeight = $word.CentimetersToPoints(29.7)
            $ps.LeftMargin = $word.CentimetersToPoints(2.5); $ps.RightMargin = $word.CentimetersToPoints(2)
            $ps.TopMargin = $word.CentimetersToPoints(2); $ps.BottomMargin = $word.CentimetersToPoints(2)
            foreach ($t in @($doc.Tables)) { $t.AutoFitBehavior(2) }  # vừa khổ trang
            $r = $doc.Content
            if ($r.Find.Execute("TOCPLACEHOLDER")) { $r.Text = ""; $doc.TablesOfContents.Add($r, $true, 2, 3) | Out-Null }
            $doc.Sections(1).Footers(1).PageNumbers.Add(1, $true) | Out-Null
            $path = [IO.Path]::ChangeExtension($path, ".docx")
            $doc.SaveAs2($path, 16)  # 16 = wdFormatDocumentDefault (.docx)
        }
        $doc.Fields.Update() | Out-Null
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $doc.Save()
        $pdf = [IO.Path]::ChangeExtension($path, ".pdf")
        $doc.ExportAsFixedFormat($pdf, 17)  # 17 = wdExportFormatPDF
        $pages = $doc.ComputeStatistics(2)  # 2 = wdStatisticPages
        $doc.Close(0)
        Write-Output "$pages pages -> $pdf"
    }
}
finally { $word.Quit() }
