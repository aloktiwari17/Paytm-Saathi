# Windows text shaping for Latin and Devanagari synthetic fixtures.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$out = Join-Path $PSScriptRoot "../.eval-cache/ocr"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$cases = Get-Content -LiteralPath (Join-Path $PSScriptRoot "ocr_cases.json") -Raw -Encoding UTF8 | ConvertFrom-Json
for ($i = 0; $i -lt $cases.Count; $i++) {
    $lang, $domain, $body = $cases[$i]
    $fontName = if ($lang -in "mr","hi") {"Nirmala UI"} else {"Arial"}
    foreach ($scale in 1.0,0.52) {
        $lines = $body -split "\n"
        $height = 48 + $lines.Count * 56
        $image = [Drawing.Bitmap]::new([int](1000*$scale), [int]($height*$scale))
        $g = [Drawing.Graphics]::FromImage($image)
        $font = [Drawing.Font]::new($fontName, [single](32*$scale), [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
        try {
            $g.Clear($(if ($domain -eq "loan") {[Drawing.Color]::White} else {[Drawing.Color]::FromArgb(225,252,215)}))
            $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            for ($j=0; $j -lt $lines.Count; $j++) {
                if ($g.MeasureString($lines[$j],$font).Width -gt $image.Width - 32*$scale) {throw "Clipped case $i"}
                $g.DrawString($lines[$j],$font,[Drawing.Brushes]::Black,[single](25*$scale),[single]((15+56*$j)*$scale))
            }
            $quality = if ($scale -eq 1) {"clean"} else {"small"}
            $image.Save((Join-Path $out "$i-$quality.png"), [Drawing.Imaging.ImageFormat]::Png)
        } finally {
            $font.Dispose()
            $g.Dispose()
            $image.Dispose()
        }
    }
}
