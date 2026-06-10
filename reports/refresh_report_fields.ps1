# refresh_report_fields.ps1
#
# build_final_report.py uretilen .docx'i acar, tum TOC ve PAGE/NUMPAGES
# field'larini Word'un kendi motoruyla guncellemeden (Word'de F9'un
# yaptiklarinin esdegeri), kaydeder ve kapatir. Word'un bir kez acilmasi
# yeterlidir; otomasyon sirasinda kullanici etkilesimi gerekmez.
#
# Gereksinim: Microsoft Word yuklu olmali (Word.Application COM nesnesi).
#
# Kullanim:
#   .\refresh_report_fields.ps1
#   .\refresh_report_fields.ps1 -DocPath "C:\path\to\rapor.docx"

param(
    [string]$DocPath = (Join-Path -Path $PSScriptRoot -ChildPath "RobotKOL_Bitirme_Projesi_Final_Raporu.docx")
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $DocPath)) {
    Write-Error "Dosya bulunamadi: $DocPath"
    exit 1
}

Write-Host "Aciliyor: $DocPath"

$word = $null
$doc = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0  # wdAlertsNone

    $doc = $word.Documents.Open([string]$DocPath, $false, $false)

    # 1) Tum content fields (PAGE, NUMPAGES, TOC placeholder vs.)
    foreach ($section in $doc.Sections) {
        foreach ($header in $section.Headers) {
            $null = $header.Range.Fields.Update()
        }
        foreach ($footer in $section.Footers) {
            $null = $footer.Range.Fields.Update()
        }
    }
    $null = $doc.Fields.Update()

    # 2) Icindekiler tablosu (TOC field)
    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }

    # 3) Tekrar bir global Fields.Update — TOC guncellemesi sayfa numaralarini
    #    degistirmis olabilir; PAGE field'larin son halini yansitir.
    $null = $doc.Fields.Update()

    $doc.Save()
    Write-Host "Guncelleme tamamlandi: $DocPath"
}
catch {
    Write-Error "Hata: $($_.Exception.Message)"
    throw
}
finally {
    if ($doc) {
        $doc.Close([ref]$false)
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null
    }
    if ($word) {
        $word.Quit()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
