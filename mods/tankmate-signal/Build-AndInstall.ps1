#Requires -Version 5.1

[CmdletBinding()]
param(
    [string] $GameRoot = 'D:\Games\Wargaming.net\World_of_Tanks_EU',
    [switch] $PackageOnly
)

$ErrorActionPreference = 'Stop'

function ConvertTo-PythonPathLiteral([string] $Path) {
    $json = ConvertTo-Json -InputObject $Path -Compress
    # PyRun_SimpleString receives an ANSI string, so keep the Python source ASCII.
    [regex]::Replace($json, '[^\x00-\x7f]', {
        param($Match)
        '\u{0:x4}' -f [int][char]$Match.Value
    })
}

function Publish-Package([string] $Staging, [string] $Destination) {
    if ([IO.File]::Exists($Destination)) {
        [IO.File]::Replace($Staging, $Destination, [NullString]::Value)
    } else {
        [IO.File]::Move($Staging, $Destination)
    }
}

function Test-BattleMovieCompatibility([string] $GameRoot, [string] $MetadataPath, [string] $StockMovie, [string] $Builder) {
    $packageDirectory = Join-Path $GameRoot 'res/packages'
    if (-not (Test-Path -LiteralPath $packageDirectory -PathType Container)) {
        return  # The release builder has only the Python runtime.
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $metadata = Get-Content -LiteralPath $MetadataPath -Raw | ConvertFrom-Json
    $expected = @{
        "gui/flash/$StockMovie" = $metadata.base_swf_sha256
        'gui/flash/battle.swf' = $metadata.battle_swf_sha256
    }
    foreach ($packageFile in (Get-ChildItem -LiteralPath $packageDirectory -Filter 'gui*.pkg' -File | Sort-Object Name)) {
        $archive = [IO.Compression.ZipFile]::OpenRead($packageFile.FullName)
        try {
            foreach ($name in @($expected.Keys)) {
                $entry = $archive.GetEntry($name)
                if ($null -eq $entry) { continue }
                $stream = $entry.Open()
                try {
                    $hash = (Get-FileHash -InputStream $stream -Algorithm SHA256).Hash
                } finally {
                    $stream.Dispose()
                }
                if ($hash -ne $expected[$name]) {
                    throw "The installed $name changed. Rebuild it with mods/tankmate-signal/tools/$Builder before packaging."
                }
                $expected.Remove($name)
            }
        } finally {
            $archive.Dispose()
        }
    }
    if ($expected.Count) {
        throw "Could not locate the native $StockMovie or battle.swf in the installed client packages."
    }
}

function Write-StatusTexture([string] $Text, [Drawing.Color] $Color, [string] $Path) {
    $bitmap = [Drawing.Bitmap]::new(320, 44)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $font = [Drawing.Font]::new('Segoe UI', 15, [Drawing.GraphicsUnit]::Pixel)
    $brush = [Drawing.SolidBrush]::new($Color)
    try {
        $graphics.ScaleTransform(2, 2)
        $graphics.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $format = [Drawing.StringFormat]::GenericTypographic
        try {
            $graphics.DrawString($Text, $font, $brush, 0, 2, $format)
        } finally { $format.Dispose() }
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $brush.Dispose()
        $font.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}

function Write-BannerTextTexture([string] $Text, [string] $Path, [Drawing.Color] $Color, [bool] $Caps, [bool] $Bold, [string] $FontFamilyOverride) {
    # Render at twice the nominal HUD size. Build-time font fallback also covers
    # scripts missing from the client's native BigWorld text fonts.
    # GDI's typographic bounds can exclude overhang from stacked accents.
    $padding = 36
    $measurementSurface = [Drawing.Bitmap]::new(1, 1)
    $measurementGraphics = [Drawing.Graphics]::FromImage($measurementSurface)
    $fontFamily = if ($FontFamilyOverride) { $FontFamilyOverride } elseif ($Caps) { 'Bahnschrift' } else { 'Segoe UI' }
    $fontStyle = if ($Caps -or $Bold) { [Drawing.FontStyle]::Bold } else { [Drawing.FontStyle]::Regular }
    $font = [Drawing.Font]::new($fontFamily, 36, $fontStyle, [Drawing.GraphicsUnit]::Pixel)
    $format = [Drawing.StringFormat]::GenericTypographic
    try {
        $measurementGraphics.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $extent = $measurementGraphics.MeasureString($Text, $font, [Drawing.PointF]::Empty, $format)
        $width = [int][Math]::Ceiling($extent.Width) + 2 * $padding
        $height = [int][Math]::Ceiling($extent.Height) + 2 * $padding
        $bitmap = [Drawing.Bitmap]::new($width, $height, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
        try {
            $graphics = [Drawing.Graphics]::FromImage($bitmap)
            $brush = [Drawing.SolidBrush]::new($Color)
            try {
                $graphics.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
                $graphics.DrawString($Text, $font, $brush, $padding, $padding, $format)
            } finally {
                $brush.Dispose()
                $graphics.Dispose()
            }

            $surface = [Drawing.Rectangle]::new(0, 0, $width, $height)
            $bits = $bitmap.LockBits($surface, [Drawing.Imaging.ImageLockMode]::ReadOnly,
                [Drawing.Imaging.PixelFormat]::Format32bppArgb)
            try {
                $pixels = [byte[]]::new($bits.Stride * $height)
                [Runtime.InteropServices.Marshal]::Copy($bits.Scan0, $pixels, 0, $pixels.Length)
            } finally { $bitmap.UnlockBits($bits) }

            $left = $width
            $right = -1
            $top = $height
            $bottom = -1
            for ($y = 0; $y -lt $height; $y++) {
                $rowAlpha = $y * $bits.Stride + 3
                for ($x = 0; $x -lt $width; $x++) {
                    if ($pixels[$rowAlpha + 4 * $x] -eq 0) { continue }
                    if ($x -lt $left) { $left = $x }
                    if ($x -gt $right) { $right = $x }
                    if ($y -lt $top) { $top = $y }
                    $bottom = $y
                }
            }
            if ($right -lt $left) { throw "No glyphs rendered for banner caption '$Text'." }
            if ($left -eq 0 -or $top -eq 0 -or $right -eq $width - 1 -or $bottom -eq $height - 1) {
                throw "Glyphs clipped for banner caption '$Text'."
            }

            # Keep the ink RGB in transparent pixels so linear filtering does
            # not darken the edges of the alpha mask against transparent black.
            $inkWidth = $right - $left + 3
            $inkHeight = $bottom - $top + 3
            $texture = [Drawing.Bitmap]::new($inkWidth, $inkHeight, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
            try {
                $crop = [Drawing.Rectangle]::new(0, 0, $inkWidth, $inkHeight)
                $inkBits = $texture.LockBits($crop, [Drawing.Imaging.ImageLockMode]::WriteOnly,
                    [Drawing.Imaging.PixelFormat]::Format32bppArgb)
                try {
                    $ink = [byte[]]::new($inkBits.Stride * $inkHeight)
                    for ($y = 0; $y -lt $inkHeight; $y++) {
                        $sourceIndex = ($top - 1 + $y) * $bits.Stride + 4 * ($left - 1)
                        $targetIndex = $y * $inkBits.Stride
                        for ($x = 0; $x -lt $inkWidth; $x++) {
                            $ink[$targetIndex] = $Color.B
                            $ink[$targetIndex + 1] = $Color.G
                            $ink[$targetIndex + 2] = $Color.R
                            $ink[$targetIndex + 3] = $pixels[$sourceIndex + 3]
                            $sourceIndex += 4
                            $targetIndex += 4
                        }
                    }
                    [Runtime.InteropServices.Marshal]::Copy($ink, 0, $inkBits.Scan0, $ink.Length)
                } finally { $texture.UnlockBits($inkBits) }
                $texture.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
                # The crop drops each caption's own ascent and descent, so keep the
                # baseline row to let styles align every locale to the same text line.
                $family = $font.FontFamily
                $ascent = $family.GetCellAscent($fontStyle) * $font.Size / $family.GetEmHeight($fontStyle)
                $baseline = [int][Math]::Round($padding + $ascent - ($top - 1))
                return @($texture.Width, $texture.Height, $baseline)
            } finally { $texture.Dispose() }
        } finally { $bitmap.Dispose() }
    } finally {
        $format.Dispose()
        $font.Dispose()
        $measurementGraphics.Dispose()
        $measurementSurface.Dispose()
    }
}

function Add-BannerTextPaletteEntry($Palette, [string] $Name, [bool] $Caps, [string] $Color, [bool] $Bold, [string] $Font) {
    if ($Color -notmatch '^#[a-f0-9]{6}$') { throw "Invalid banner caption color '$Color'." }
    $suffix = if ($Caps) { '-caps' } elseif ($Bold) { '-bold' } else { '' }
    if ($Font) { $suffix += '-' + $Font.ToLowerInvariant() }
    $hex = $Color.Substring(1).ToLowerInvariant()
    $Palette["$Name$suffix-$hex"] = @{
        Name = $Name
        Caps = $Caps
        Bold = $Bold
        Font = $Font
        Color = [Drawing.ColorTranslator]::FromHtml($Color)
    }
}

function Get-BannerTextPalette($Styles) {
    $palette = [ordered]@{}
    foreach ($style in $Styles) {
        if ($style.id -eq 'classic') { continue }
        foreach ($state in 'online', 'offline', 'passive') {
            $layout = $style.$state
            $name = if ($state -eq 'offline') { 'offline' } else { 'online' }
            $color = $layout.statusColor
            if (-not $color) { $color = $layout.stateColor }
            if (-not $color) {
                $color = if ($name -eq 'offline') { '#E16D5D' } else { '#9CC280' }
            }
            Add-BannerTextPaletteEntry $palette $name ([bool]$layout.statusCaps) $color ([bool]$style.typography.statusBold) $style.typography.statusFont
        }
        $action = $style.online
        $caps = [bool]$action.messageCaps
        $color = if ($action.messageColor) { $action.messageColor } else { '#F1EADB' }
        foreach ($state in 'ready', 'sent', 'failed', 'pending', 'unavailable') {
            Add-BannerTextPaletteEntry $palette $state $caps $color ([bool]$style.typography.messageBold)
        }
        $hoverColor = if ([Convert]::ToInt32($color.Substring(1), 16) -ge 0x404040) { '#FFFFFF' } else { '#52402A' }
        Add-BannerTextPaletteEntry $palette 'ready' $caps $hoverColor ([bool]$style.typography.messageBold)
    }
    return $palette
}

$bannerResultColors = @{ sent = '#33462D'; failed = '#612D2C' }

function Write-WhisperTexture([string] $Text, [string] $State, [string] $Path) {
    $bitmap = [Drawing.Bitmap]::new(312, 168)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $outline = [Drawing.Drawing2D.GraphicsPath]::new()
    $format = [Drawing.StringFormat]::new()
    $font = [Drawing.Font]::new('Segoe UI', 18, [Drawing.GraphicsUnit]::Pixel)
    $background = '#806032'
    $foreground = '#F1EADB'
    $border = '#C1AA79'
    if ($State.EndsWith('-hover')) { $background = '#99763D'; $border = '#E0C58D' }
    if ($State -eq 'sent') { $background = $bannerResultColors.sent; $foreground = '#F1EADB'; $border = '#54754E' }
    if ($State -eq 'failed') { $background = $bannerResultColors.failed; $foreground = '#F1EADB'; $border = '#B96B63' }
    if ($State -in @('pending', 'unavailable')) {
        $background = '#282829'; $foreground = '#AAA9A6'; $border = '#545250'
    }
    $fillBrush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($background))
    $textBrush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($foreground))
    $borderPen = [Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml($border), 1)
    try {
        $graphics.ScaleTransform(2, 2)
        $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $graphics.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $points = [Drawing.PointF[]]@(
            [Drawing.PointF]::new(24.5, 0.5), [Drawing.PointF]::new(145.5, 0.5),
            [Drawing.PointF]::new(155.5, 10.5), [Drawing.PointF]::new(155.5, 73.5),
            [Drawing.PointF]::new(145.5, 83.5), [Drawing.PointF]::new(0.5, 83.5)
        )
        $outline.AddPolygon($points)
        $outline.CloseFigure()
        $graphics.FillPath($fillBrush, $outline)
        $graphics.DrawPath($borderPen, $outline)
        while ($graphics.MeasureString($Text, $font).Width -gt 122 -and $font.Size -gt 10) {
            $nextSize = $font.Size - 0.5
            $font.Dispose()
            $font = [Drawing.Font]::new('Segoe UI', $nextSize, [Drawing.GraphicsUnit]::Pixel)
        }
        if ($graphics.MeasureString($Text, $font).Width -gt 122) { throw "Button label is too wide: '$Text'." }
        $format.Alignment = [Drawing.StringAlignment]::Center
        $format.LineAlignment = [Drawing.StringAlignment]::Center
        $labelTop = if ($State -in 'sent', 'failed') { 27 } else { 8 }
        $graphics.DrawString($Text, $font, $textBrush, [Drawing.RectangleF]::new(27, $labelTop, 124, 30), $format)
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $font.Dispose()
        $format.Dispose()
        $outline.Dispose()
        $fillBrush.Dispose()
        $textBrush.Dispose()
        $borderPen.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}

function Write-BannerResultTexture([string] $Source, $Layout, [string] $State, [string] $Path) {
    $image = [Drawing.Bitmap]::new($Source)
    $bitmap = $image.Clone()
    try {
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($bannerResultColors[$State]))
        try {
            $graphics.ScaleTransform(2, 2)
            $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
            $points = foreach ($point in $Layout.resultFill) {
                [Drawing.PointF]::new($point[0], $point[1])
            }
            $graphics.FillPolygon($brush, [Drawing.PointF[]]$points)
        } finally {
            $brush.Dispose()
            $graphics.Dispose()
        }

        # Keep the original silhouette where the painted block meets the outside edge.
        $bounds = [Drawing.Rectangle]::new(0, 0, $image.Width, $image.Height)
        $format = [Drawing.Imaging.PixelFormat]::Format32bppArgb
        $sourcePixels = $image.LockBits($bounds, [Drawing.Imaging.ImageLockMode]::ReadOnly, $format)
        try {
            $resultPixels = $bitmap.LockBits($bounds, [Drawing.Imaging.ImageLockMode]::ReadWrite, $format)
            try {
                $sourceRow = [byte[]]::new($image.Width * 4)
                $resultRow = [byte[]]::new($image.Width * 4)
                for ($row = 0; $row -lt $image.Height; $row++) {
                    $sourcePointer = [IntPtr]::Add($sourcePixels.Scan0, $row * $sourcePixels.Stride)
                    $resultPointer = [IntPtr]::Add($resultPixels.Scan0, $row * $resultPixels.Stride)
                    [Runtime.InteropServices.Marshal]::Copy($sourcePointer, $sourceRow, 0, $sourceRow.Length)
                    [Runtime.InteropServices.Marshal]::Copy($resultPointer, $resultRow, 0, $resultRow.Length)
                    for ($alpha = 3; $alpha -lt $sourceRow.Length; $alpha += 4) {
                        $resultRow[$alpha] = $sourceRow[$alpha]
                    }
                    [Runtime.InteropServices.Marshal]::Copy($resultRow, 0, $resultPointer, $resultRow.Length)
                }
            } finally {
                $bitmap.UnlockBits($resultPixels)
            }
        } finally {
            $image.UnlockBits($sourcePixels)
        }
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $bitmap.Dispose()
        $image.Dispose()
    }
}

function Write-NotificationTexture([string] $Path) {
    $bitmap = [Drawing.Bitmap]::new(824, 168)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $outline = [Drawing.Drawing2D.GraphicsPath]::new()
    $background = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(246, 34, 36, 37))
    $border = [Drawing.Pen]::new([Drawing.Color]::FromArgb(255, 119, 120, 111), 1)
    try {
        $graphics.ScaleTransform(2, 2)
        $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $points = [Drawing.PointF[]]@(
            [Drawing.PointF]::new(0.5, 12.5), [Drawing.PointF]::new(12.5, 0.5),
            [Drawing.PointF]::new(399.5, 0.5), [Drawing.PointF]::new(411.5, 12.5),
            [Drawing.PointF]::new(411.5, 71.5), [Drawing.PointF]::new(399.5, 83.5),
            [Drawing.PointF]::new(12.5, 83.5), [Drawing.PointF]::new(0.5, 71.5)
        )
        $outline.AddPolygon($points)
        $outline.CloseFigure()
        $graphics.FillPath($background, $outline)
        $graphics.DrawPath($border, $outline)
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $border.Dispose()
        $background.Dispose()
        $outline.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}

function Write-ProfileTexture([bool] $Online, [string] $Path) {
    $bitmap = [Drawing.Bitmap]::new(128, 128)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $person = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(223, 218, 204))
    $dotColor = if ($Online) { [Drawing.Color]::FromArgb(156, 194, 128) } else { [Drawing.Color]::FromArgb(225, 109, 93) }
    $dot = [Drawing.SolidBrush]::new($dotColor)
    $dotBorder = [Drawing.Pen]::new([Drawing.Color]::FromArgb(34, 36, 37), 4)
    try {
        $graphics.ScaleTransform(2, 2)
        $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $graphics.SetClip([Drawing.RectangleF]::new(0, 0, 64, 54))
        $graphics.FillEllipse($person, 18, 3, 26, 26)
        $graphics.FillEllipse($person, 7, 31, 48, 43)
        $graphics.ResetClip()
        $graphics.FillEllipse($dot, 45, 44, 16, 16)
        $graphics.DrawEllipse($dotBorder, 45, 44, 16, 16)
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $dotBorder.Dispose(); $dot.Dispose(); $person.Dispose()
        $graphics.Dispose(); $bitmap.Dispose()
    }
}


function Write-KeycapTexture([string] $Path) {
    $bitmap = [Drawing.Bitmap]::new(156, 44)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $outline = [Drawing.Drawing2D.GraphicsPath]::new()
    $border = [Drawing.Pen]::new([Drawing.Color]::FromArgb(225, 241, 234, 219), 1)
    try {
        $graphics.ScaleTransform(2, 2)
        $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $outline.AddArc(0.5, 0.5, 6, 6, 180, 90)
        $outline.AddArc(71.5, 0.5, 6, 6, 270, 90)
        $outline.AddArc(71.5, 15.5, 6, 6, 0, 90)
        $outline.AddArc(0.5, 15.5, 6, 6, 90, 90)
        $outline.CloseFigure()
        $graphics.DrawPath($border, $outline)
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $border.Dispose(); $outline.Dispose(); $graphics.Dispose(); $bitmap.Dispose()
    }
}

$pythonDll = Join-Path $GameRoot 'win64/python27.dll'
if (-not (Test-Path -LiteralPath $pythonDll -PathType Leaf)) {
    throw "World of Tanks Python runtime not found at '$pythonDll'. Pass the game installation folder with -GameRoot."
}
$pythonDll = (Get-Item -LiteralPath $pythonDll).FullName
$pythonSources = Join-Path $PSScriptRoot 'src/python'
$translations = Join-Path $PSScriptRoot 'src/translations'
$scaleformAssets = Join-Path $PSScriptRoot 'assets/scaleform'
Test-BattleMovieCompatibility $GameRoot (Join-Path $scaleformAssets 'battle-messenger.build.json') 'battleMessenger.swf' 'build_battle_messenger_ui.py'
Test-BattleMovieCompatibility $GameRoot (Join-Path $scaleformAssets 'battle-roster.build.json') 'playersPanel.swf' 'build_battle_friend_ui.py'
Test-BattleMovieCompatibility $GameRoot (Join-Path $scaleformAssets 'battle-vehicle-markers.build.json') 'battleVehicleMarkersApp.swf' 'build_battle_friend_ui.py'
$version = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'VERSION')).Trim()
if ($version -cnotmatch '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$') {
    throw "VERSION must contain a major.minor.patch version."
}
$moduleName = 'mod_tankmate_signal'
$source = Join-Path $pythonSources "$moduleName.py"
$packageName = 'tankmate-signal.wotmod'
$outputDirectory = Join-Path $PSScriptRoot 'dist'
[IO.Directory]::CreateDirectory($outputDirectory) | Out-Null
$package = Join-Path $outputDirectory $packageName
$installStaging = $null
if (-not $PackageOnly) {
    $modsRoot = Join-Path $GameRoot 'mods'
    $latestFolder = Get-ChildItem -LiteralPath $modsRoot -Directory |
        Where-Object { [version]::TryParse($_.Name, [ref] $null) } |
        Sort-Object -Property { [version] $_.Name } -Descending |
        Select-Object -First 1
    if ($null -eq $latestFolder) {
        throw "No numbered World of Tanks mod folders were found in '$modsRoot'."
    }
    $destination = Join-Path $latestFolder.FullName $packageName
    $installStaging = "$destination.$([guid]::NewGuid().ToString('N')).tmp"
}

if (-not ('WotmodBuilder' -as [type])) {
    Add-Type -Path (Join-Path $PSScriptRoot '../../tools/WotmodBuilder.cs')
}

$bytecode = [IO.Path]::GetTempFileName()
$battlePmBytecode = [IO.Path]::GetTempFileName()
$battleFriendBytecode = [IO.Path]::GetTempFileName()
$modUiBytecode = [IO.Path]::GetTempFileName()
$statusImages = [ordered]@{}
$textureRoot = 'res/gui/maps/icons/tankmate_signal'
$buildStaging = "$package.$([guid]::NewGuid().ToString('N')).tmp"
try {
    if ($PSVersionTable.PSEdition -eq 'Desktop') {
        Add-Type -AssemblyName System.Drawing
    } else {
        Add-Type -AssemblyName System.Drawing.Common
    }
    $statusLabelsPath = Join-Path $translations 'status-labels.json'
    $labels = Get-Content -LiteralPath $statusLabelsPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $labels.en) { throw 'The status label catalog must contain an English fallback.' }
    $onlineColor = [Drawing.Color]::FromArgb(156, 194, 128)
    $offlineColor = [Drawing.Color]::FromArgb(225, 109, 93)
    foreach ($language in ($labels.PSObject.Properties | Sort-Object Name)) {
        $locale = $language.Name
        $pair = $language.Value
        if ($locale -cnotmatch '^[a-z]{2}(-[a-z]{2})?$' -or $pair.Count -ne 2 -or
            [string]::IsNullOrWhiteSpace($pair[0]) -or [string]::IsNullOrWhiteSpace($pair[1])) {
            throw "Invalid status labels for '$locale'."
        }
        $onlinePath = "$textureRoot/status-$locale-online.png"
        $offlinePath = "$textureRoot/status-$locale-offline.png"
        $statusImages[$onlinePath] = [IO.Path]::GetTempFileName()
        $statusImages[$offlinePath] = [IO.Path]::GetTempFileName()
        Write-StatusTexture $pair[0] $onlineColor $statusImages[$onlinePath]
        Write-StatusTexture $pair[1] $offlineColor $statusImages[$offlinePath]
    }
    $whisperLabelsPath = Join-Path $translations 'whisper-labels.json'
    $whisperLabels = Get-Content -LiteralPath $whisperLabelsPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $bannerStylesPath = Join-Path $translations 'banner-styles.json'
    $bannerStyles = Get-Content -LiteralPath $bannerStylesPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $captionPalette = Get-BannerTextPalette $bannerStyles.styles
    $captionSizes = [ordered]@{}
    foreach ($language in ($labels.PSObject.Properties | Sort-Object Name)) {
        $locale = $language.Name
        $translation = $whisperLabels.$locale
        foreach ($key in @('ready', 'sent', 'failed', 'pending', 'unavailable', 'message', 'message_hangar')) {
            if ([string]::IsNullOrWhiteSpace($translation.$key)) { throw "Missing whisper translation '$locale.$key'." }
        }
        foreach ($state in @('ready', 'ready-hover', 'sent', 'failed', 'pending', 'unavailable')) {
            $asset = "$textureRoot/whisper-$locale-$state.png"
            $statusImages[$asset] = [IO.Path]::GetTempFileName()
            $labelKey = $state.Replace('-hover', '')
            Write-WhisperTexture $translation.$labelKey $state $statusImages[$asset]
        }
        $captions = [ordered]@{ online = $language.Value[0]; offline = $language.Value[1] }
        foreach ($state in 'ready', 'sent', 'failed', 'pending', 'unavailable') {
            $captions[$state] = [string] $translation.$state
        }
        foreach ($variant in $captionPalette.GetEnumerator()) {
            $stem = "text-$locale-$($variant.Key)"
            $asset = "$textureRoot/$stem.png"
            $statusImages[$asset] = [IO.Path]::GetTempFileName()
            $text = $captions[$variant.Value.Name]
            if ($variant.Value.Caps) { $text = $text.ToUpperInvariant() }
            $captionSizes[$stem] = Write-BannerTextTexture $text $statusImages[$asset] $variant.Value.Color $variant.Value.Caps $variant.Value.Bold $variant.Value.Font
        }
    }
    $captionSizesAsset = "$textureRoot/banner-text-sizes.json"
    $statusImages[$captionSizesAsset] = [IO.Path]::GetTempFileName()
    [IO.File]::WriteAllText($statusImages[$captionSizesAsset], (ConvertTo-Json -InputObject $captionSizes -Compress),
        [Text.UTF8Encoding]::new($false))
    foreach ($state in @('online', 'offline')) {
        $asset = "$textureRoot/profile-$state.png"
        $statusImages[$asset] = [IO.Path]::GetTempFileName()
        Write-ProfileTexture ($state -eq 'online') $statusImages[$asset]
    }
    $statusImages["$textureRoot/plate.png"] = [IO.Path]::GetTempFileName()
    Write-NotificationTexture $statusImages["$textureRoot/plate.png"]
    $statusImages["$textureRoot/shortcut-keycap.png"] = [IO.Path]::GetTempFileName()
    Write-KeycapTexture $statusImages["$textureRoot/shortcut-keycap.png"]
    $statusImages["$textureRoot/status-rule.png"] = [IO.Path]::GetTempFileName()
    $ruleBitmap = [Drawing.Bitmap]::new(2, 2)
    try {
        foreach ($x in 0..1) { foreach ($y in 0..1) { $ruleBitmap.SetPixel($x, $y, [Drawing.Color]::White) } }
        $ruleBitmap.Save($statusImages["$textureRoot/status-rule.png"], [Drawing.Imaging.ImageFormat]::Png)
    } finally { $ruleBitmap.Dispose() }

    $sourceLiteral = ConvertTo-PythonPathLiteral $source
    $bytecodeLiteral = ConvertTo-PythonPathLiteral $bytecode
    $battlePmSourceLiteral = ConvertTo-PythonPathLiteral (Join-Path $pythonSources 'tankmate_battle_pm.py')
    $battlePmBytecodeLiteral = ConvertTo-PythonPathLiteral $battlePmBytecode
    $battleFriendSourceLiteral = ConvertTo-PythonPathLiteral (Join-Path $pythonSources 'tankmate_battle_friends.py')
    $battleFriendBytecodeLiteral = ConvertTo-PythonPathLiteral $battleFriendBytecode
    $modUiSourceLiteral = ConvertTo-PythonPathLiteral (Join-Path $PSScriptRoot '../../shared/mod-ui/mod_ui.py')
    $modUiBytecodeLiteral = ConvertTo-PythonPathLiteral $modUiBytecode
    [WotmodBuilder]::Run($pythonDll, @"
import imp
import marshal

for source_path, bytecode_path, module in (
        (u$sourceLiteral, u$bytecodeLiteral, '$moduleName.py'),
        (u$battlePmSourceLiteral, u$battlePmBytecodeLiteral, 'tankmate_battle_pm.py'),
        (u$battleFriendSourceLiteral, u$battleFriendBytecodeLiteral, 'tankmate_battle_friends.py'),
        (u$modUiSourceLiteral, u$modUiBytecodeLiteral, 'tankmate_mod_ui.py')):
    with open(source_path, 'rb') as source:
        code = compile(source.read().replace('\r\n', '\n'), module, 'exec')
    with open(bytecode_path, 'wb') as bytecode:
        bytecode.write(imp.get_magic() + '\x00' * 4)
        marshal.dump(code, bytecode)
"@)

    $manifest = @"
<root>
    <id>local.friendpresence.probe</id>
    <version>$version</version>
    <name>Tankmate Signal</name>
    <description>World of Tanks friend presence notifications</description>
</root>
"@
    $assets = [ordered]@{
        "res/scripts/client/gui/mods/$moduleName.pyc" = $bytecode
        "res/scripts/client/gui/mods/tankmate_battle_pm.pyc" = $battlePmBytecode
        "res/scripts/client/gui/mods/tankmate_battle_friends.pyc" = $battleFriendBytecode
        "res/scripts/client/gui/mods/tankmate_mod_ui.pyc" = $modUiBytecode
        "$textureRoot/status-labels.json" = $statusLabelsPath
        "$textureRoot/whisper-labels.json" = $whisperLabelsPath
        "$textureRoot/banner-styles.json" = $bannerStylesPath
        "$textureRoot/battle-friend-labels.json" = (Join-Path $translations 'battle-friend-labels.json')
        "res/gui/flash/tankmateSettings.swf" = (Join-Path $scaleformAssets 'settings-window.swf')
        "res/gui/flash/tankmateWelcome.swf" = (Join-Path $scaleformAssets 'welcome-dialog.swf')
        "res/gui/flash/battleMessenger.swf" = (Join-Path $scaleformAssets 'battle-messenger.swf')
        "res/gui/flash/playersPanel.swf" = (Join-Path $scaleformAssets 'battle-roster.swf')
        # Not the stock name: XVM ships that path, and the client drops a whole package on a shared file.
        "res/gui/flash/tankmateVehicleMarkers.swf" = (Join-Path $scaleformAssets 'battle-vehicle-markers.swf')
        "$textureRoot/battle-vehicle-markers.build.json" = (Join-Path $scaleformAssets 'battle-vehicle-markers.build.json')
        "res/system/fonts/tankmate_banner.font" = (Join-Path $PSScriptRoot 'assets/fonts/tankmate_banner.font')
        "res/system/fonts/tankmate_banner_bold.font" = (Join-Path $PSScriptRoot 'assets/fonts/tankmate_banner_bold.font')
        "$textureRoot/welcome-labels.json" = (Join-Path $translations 'welcome-labels.json')
    }
    $bannerArt = Join-Path $PSScriptRoot 'assets/banners'
    foreach ($style in $bannerStyles.styles) {
        if ($style.id -eq 'classic') { continue }
        foreach ($state in 'online', 'offline', 'passive') {
            $filename = "plate-$($style.id)-$state.png"
            $assets["$textureRoot/$filename"] = Join-Path $bannerArt $filename
        }
        $online = Join-Path $bannerArt "plate-$($style.id)-online.png"
        foreach ($state in 'sent', 'failed') {
            $asset = "$textureRoot/plate-$($style.id)-$state.png"
            $statusImages[$asset] = [IO.Path]::GetTempFileName()
            Write-BannerResultTexture $online $style.online $state $statusImages[$asset]
        }
    }
    foreach ($name in $statusImages.Keys) { $assets[$name] = $statusImages[$name] }
    [WotmodBuilder]::WritePackage($buildStaging, $manifest, $assets.Keys, $assets.Values)

    Publish-Package $buildStaging $package
    Write-Output "Packaged $package"
    if ($PackageOnly) {
        return
    }
    [IO.File]::Copy($package, $installStaging)
    try {
        Publish-Package $installStaging $destination
    } catch {
        if ($_.Exception.InnerException -is [IO.IOException] -and
            ($_.Exception.InnerException.HResult -band 65535) -in 32, 33) {
            throw "World of Tanks is using '$destination'. Close the game and rerun this script."
        }
        throw
    }
    Write-Output "Installed $destination"
    $configDirectory = Join-Path $GameRoot 'mods/configs'
    $configPath = Join-Path $configDirectory 'tankmate_signal.json'
    if (-not (Test-Path -LiteralPath $configPath)) {
        [IO.Directory]::CreateDirectory($configDirectory) | Out-Null
        [IO.File]::WriteAllText($configPath, '{ "whisper_hotkey": "CTRL+T", "dev_mode": false }' + [Environment]::NewLine,
            [Text.UTF8Encoding]::new($false))
    }
} finally {
    foreach ($temporaryFile in (@($bytecode, $battlePmBytecode, $battleFriendBytecode, $modUiBytecode, $buildStaging, $installStaging) + @($statusImages.Values))) {
        if ($temporaryFile -and (Test-Path -LiteralPath $temporaryFile)) {
            Remove-Item -LiteralPath $temporaryFile
        }
    }
}
