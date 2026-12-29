param(
    [Parameter(Mandatory = $true)]
    [string]$JdkHome,
    [switch]$Release
)
$ErrorActionPreference = 'Stop'
$jdkPath = (Resolve-Path -LiteralPath $JdkHome).Path
if (-not (Test-Path -LiteralPath (Join-Path $jdkPath 'bin/java.exe'))) {
    throw 'JdkHome must point to a JDK 11 directory.'
}
$previousJavaHome = $env:JAVA_HOME
$previousPubHost = $env:PUB_HOSTED_URL
$repoRoot = Split-Path -Parent $PSScriptRoot
try {
    $env:JAVA_HOME = $jdkPath
    if (!$env:PUB_HOSTED_URL) { $env:PUB_HOSTED_URL = 'https://pub.dev' }
    Push-Location -LiteralPath $repoRoot
    try {
        & flutter pub get
        if ($LASTEXITCODE -ne 0) { throw 'flutter pub get failed' }
        $mode = if ($Release) { 'release' } else { 'debug' }
        if ($Release -and !(Test-Path -LiteralPath 'android/key.properties')) {
            throw 'Configure android/key.properties before signing a release.'
        }
        $task = if ($Release) { 'assembleRelease' } else { 'assembleDebug' }
        & ./android/gradlew.bat -p android "-Dorg.gradle.java.home=$jdkPath" $task
        if ($LASTEXITCODE -ne 0) { throw 'Android build failed' }
        $apk = Join-Path $repoRoot "build/app/outputs/flutter-apk/app-$mode.apk"
        if (!(Test-Path -LiteralPath $apk)) { throw "APK not found: $apk" }
        Write-Output $apk
    } finally {
        Pop-Location
    }
} finally {
    $env:JAVA_HOME = $previousJavaHome
    $env:PUB_HOSTED_URL = $previousPubHost
}
