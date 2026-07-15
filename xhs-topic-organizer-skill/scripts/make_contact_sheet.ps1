param(
  [Parameter(Mandatory=$true)]
  [string[]]$Folders,
  [Parameter(Mandatory=$true)]
  [string]$Output,
  [int]$Columns = 5,
  [int]$ThumbWidth = 220,
  [int]$ThumbHeight = 293
)

Add-Type -AssemblyName System.Drawing
$labelHeight = 34
$rows = [Math]::Ceiling($Folders.Count / $Columns)
$bitmap = New-Object System.Drawing.Bitmap ($Columns * $ThumbWidth), ($rows * ($ThumbHeight + $labelHeight))
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.Clear([System.Drawing.Color]::White)
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font = New-Object System.Drawing.Font('Microsoft YaHei', 18)
$black = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(25,25,25))
$gray = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(245,245,245))

try {
  for ($index = 0; $index -lt $Folders.Count; $index++) {
    $folder = $Folders[$index]
    $file = Get-ChildItem -LiteralPath $folder -File |
      Where-Object { $_.Extension -match '^\.(jpg|jpeg|png|webp|bmp)$' } |
      Sort-Object Name | Select-Object -First 1
    $x = ($index % $Columns) * $ThumbWidth
    $y = [Math]::Floor($index / $Columns) * ($ThumbHeight + $labelHeight)
    $graphics.FillRectangle($gray, $x, $y, $ThumbWidth, $ThumbHeight)
    if ($file) {
      $image = [System.Drawing.Image]::FromFile($file.FullName)
      try {
        $ratio = [Math]::Min($ThumbWidth / $image.Width, $ThumbHeight / $image.Height)
        $width = [int]($image.Width * $ratio)
        $height = [int]($image.Height * $ratio)
        $graphics.DrawImage($image, $x + [int](($ThumbWidth - $width) / 2), $y + [int](($ThumbHeight - $height) / 2), $width, $height)
      } finally {
        $image.Dispose()
      }
    }
    $label = Split-Path -Leaf $folder
    $graphics.FillRectangle($black, $x, $y + $ThumbHeight, $ThumbWidth, $labelHeight)
    $graphics.DrawString($label, $font, [System.Drawing.Brushes]::White, $x + 8, $y + $ThumbHeight + 2)
  }
  $parent = Split-Path -Parent $Output
  if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
  $bitmap.Save($Output, [System.Drawing.Imaging.ImageFormat]::Jpeg)
  Write-Output $Output
} finally {
  $font.Dispose()
  $black.Dispose()
  $gray.Dispose()
  $graphics.Dispose()
  $bitmap.Dispose()
}

