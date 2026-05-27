$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$iconPath = Join-Path $root "icone.ico"

Add-Type -AssemblyName System.Drawing

$bitmap = New-Object System.Drawing.Bitmap 256, 256
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.Clear([System.Drawing.Color]::FromArgb(127, 13, 18))

$red = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(197, 22, 29))
$white = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$dark = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(79, 7, 10))
$pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::White), 8

$graphics.FillRectangle($dark, 0, 0, 256, 256)
$graphics.FillRectangle($red, 18, 18, 220, 220)
$graphics.DrawRectangle($pen, 34, 34, 188, 188)

$font = New-Object System.Drawing.Font "Segoe UI Black", 78, ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
$format = New-Object System.Drawing.StringFormat
$format.Alignment = [System.Drawing.StringAlignment]::Center
$format.LineAlignment = [System.Drawing.StringAlignment]::Center
$graphics.DrawString("KS", $font, $white, (New-Object System.Drawing.RectangleF 0, 2, 256, 256), $format)

$memory = New-Object System.IO.MemoryStream
$bitmap.Save($memory, [System.Drawing.Imaging.ImageFormat]::Png)
$pngBytes = $memory.ToArray()

$stream = [System.IO.File]::Create($iconPath)
$writer = New-Object System.IO.BinaryWriter $stream
$writer.Write([UInt16]0)
$writer.Write([UInt16]1)
$writer.Write([UInt16]1)
$writer.Write([Byte]0)
$writer.Write([Byte]0)
$writer.Write([Byte]0)
$writer.Write([Byte]0)
$writer.Write([UInt16]1)
$writer.Write([UInt16]32)
$writer.Write([UInt32]$pngBytes.Length)
$writer.Write([UInt32]22)
$writer.Write($pngBytes)
$writer.Close()

$graphics.Dispose()
$bitmap.Dispose()
$memory.Dispose()

Write-Host "Icone criado em $iconPath"
