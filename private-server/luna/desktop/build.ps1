param([string]$Output = (Join-Path $PSScriptRoot 'dist'))

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$directory = [IO.Directory]::CreateTempSubdirectory('Luna-Ecos-build-')
$bootstrapper = Join-Path $directory.FullName 'MicrosoftEdgeWebview2Setup.exe'
try {
    Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $bootstrapper
    $signature = Get-AuthenticodeSignature -LiteralPath $bootstrapper
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(?:^|,\s*)O=Microsoft Corporation(?:,|$)') {
        throw 'A assinatura do instalador WebView2 não pôde ser confirmada.'
    }
    dotnet publish (Join-Path $PSScriptRoot 'Luna.Ecos.csproj') -c Release -o $Output "-p:WebViewBootstrapper=$bootstrapper"

    $exe = Get-Item -LiteralPath (Join-Path $Output 'Luna-Ecos-da-Brasa.exe')
    Get-FileHash -Algorithm SHA256 -LiteralPath $exe.FullName |
        ForEach-Object { $_.Hash.ToLowerInvariant() + '  ' + $exe.Name } |
        Set-Content -LiteralPath (Join-Path $Output 'SHA256SUMS.txt') -Encoding ascii
}
finally {
    if (Test-Path -LiteralPath $bootstrapper -PathType Leaf) { Remove-Item -LiteralPath $bootstrapper }
    $directory.Delete()
}
