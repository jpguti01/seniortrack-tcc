# Reescreve os numeros de pagina do sumario a partir da paginacao real do Word
# e exporta o PDF. Uso:
#   powershell -File paginar_e_exportar.ps1 -Caminho "C:\...\arquivo.docx" [-SemSumario]
param(
    [Parameter(Mandatory = $true)][string]$Caminho,
    [switch]$SemSumario
)

$ErrorActionPreference = 'Stop'
$wdActiveEndPageNumber = 3
$wdFormatPDF = 17
$wdStatisticPages = 2

function Limpar-Titulo([string]$texto) {
    $t = $texto -replace "`a", '' -replace "`r", '' -replace "`v", ''
    $t = $t -replace "\s+", ' '
    return $t.Trim().ToUpperInvariant()
}

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Caminho, $false, $false)
    $doc.Repaginate()

    if (-not $SemSumario) {
        # 1) pagina real de cada titulo do corpo
        $paginas = @{}
        $indice = 0
        foreach ($p in $doc.Paragraphs) {
            $indice++
            $nivel = $p.OutlineLevel
            if ($nivel -ge 1 -and $nivel -le 4) {
                $chave = Limpar-Titulo $p.Range.Text
                if ($chave -and -not $paginas.ContainsKey($chave)) {
                    $paginas[$chave] = $p.Range.Information($wdActiveEndPageNumber)
                }
            }
        }
        Write-Host "titulos encontrados: $($paginas.Count)"

        # 2) coleta as linhas do sumario (texto + tab + numero) no corpo do texto
        $alvos = @()
        $naoAchadas = @()
        $indice = 0
        foreach ($p in $doc.Paragraphs) {
            $indice++
            if ($p.OutlineLevel -ge 1 -and $p.OutlineLevel -le 4) { continue }
            $texto = ($p.Range.Text -replace "`r", '') -replace "`a", ''
            if ($texto -notmatch "^(.+?)\t(\d{1,3})\s*$") { continue }
            $titulo = $Matches[1]
            $antigo = $Matches[2]
            $chave = Limpar-Titulo $titulo
            if (-not $paginas.ContainsKey($chave)) { $naoAchadas += $titulo.Trim(); continue }
            $alvos += [pscustomobject]@{
                Indice = $indice; Antigo = $antigo; Nova = $paginas[$chave]; Titulo = $titulo.Trim()
            }
        }
        Write-Host "linhas de sumario reconhecidas: $($alvos.Count)"
        if ($naoAchadas.Count -gt 0) {
            Write-Host "sem titulo correspondente ($($naoAchadas.Count)):"
            $naoAchadas | ForEach-Object { Write-Host "  - $_" }
        }

        # 3) aplica de tras para frente, para nao mexer nos offsets ainda nao tratados
        $ajustadas = 0
        foreach ($alvo in ($alvos | Sort-Object Indice -Descending)) {
            if ("$($alvo.Nova)" -eq $alvo.Antigo) { continue }
            $r = $doc.Paragraphs.Item($alvo.Indice).Range
            $alvoRange = $null
            foreach ($desloc in 0, -1, 1, -2, 2, -3, 3) {
                $fim = $r.End - 1 + $desloc
                $ini = $fim - $alvo.Antigo.Length
                if ($ini -lt $r.Start) { continue }
                $tentativa = $doc.Range($ini, $fim)
                if ($tentativa.Text -eq $alvo.Antigo) { $alvoRange = $tentativa; break }
            }
            if ($null -eq $alvoRange) {
                Write-Host "  PULADO (nao localizei '$($alvo.Antigo)') em $($alvo.Titulo)"
                continue
            }
            $alvoRange.Text = "$($alvo.Nova)"
            $ajustadas++
        }
        Write-Host "linhas do sumario ajustadas: $ajustadas"
        $doc.Repaginate()
        $doc.Save()
    }

    $pdf = [System.IO.Path]::ChangeExtension($Caminho, '.pdf')
    $doc.ExportAsFixedFormat($pdf, $wdFormatPDF)
    Write-Host "paginas: $($doc.ComputeStatistics($wdStatisticPages))"
    Write-Host "pdf: $pdf"
    $doc.Close($false)
}
finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
