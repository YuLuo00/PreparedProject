param()

$ErrorActionPreference = 'Stop'
$taskRepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$taskErrors = [Collections.Generic.List[string]]::new()
$taskLinkCount = 0

foreach ($taskRequired in @('README.md', 'AGENTS.md', 'context/CURRENT.md', 'context/BUDGET.md',
    'context/IMPORT-MANIFEST.json', 'trip/Japan-Trip-2026-Christmas.md',
    'skills/flight-fare-search/SKILL.md', 'skills/debug-chrome/SKILL.md')) {
    if (-not (Test-Path -LiteralPath (Join-Path $taskRepoRoot $taskRequired))) {
        $taskErrors.Add("Missing required file: $taskRequired")
    }
}

$taskManifest = Get-Content -LiteralPath (Join-Path $taskRepoRoot 'context/IMPORT-MANIFEST.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($taskEntry in $taskManifest.files) {
    $taskCopyPath = Join-Path $taskRepoRoot $taskEntry.destination
    if (-not (Test-Path -LiteralPath $taskCopyPath -PathType Leaf)) {
        $taskErrors.Add("Missing imported file: $($taskEntry.destination)")
        continue
    }
    $taskHash = (Get-FileHash -LiteralPath $taskCopyPath -Algorithm SHA256).Hash.ToLower()
    $taskExpectedHash = if ($taskEntry.repositorySha256) { $taskEntry.repositorySha256 } else { $taskEntry.sha256 }
    if ($taskHash -ne $taskExpectedHash) {
        $taskErrors.Add("Import snapshot hash changed (review and record intentional edits): $($taskEntry.destination)")
    }
}

$taskMarkdownFiles = Get-ChildItem -LiteralPath $taskRepoRoot -File -Recurse -Filter '*.md' |
    Where-Object { $_.FullName -notmatch '[\\/]\.git[\\/]' }
foreach ($taskMarkdown in $taskMarkdownFiles) {
    $taskContent = Get-Content -LiteralPath $taskMarkdown.FullName -Raw -Encoding UTF8
    foreach ($taskMatch in [regex]::Matches($taskContent, '\[[^\]]*\]\((?<target>[^)\r\n]+)\)')) {
        $taskTarget = $taskMatch.Groups['target'].Value.Trim()
        if ($taskTarget -match '^(https?://|mailto:|data:|#)') { continue }
        $taskTarget = ($taskTarget -split '#', 2)[0].Trim('<', '>')
        $taskTarget = [Uri]::UnescapeDataString($taskTarget)
        if ([string]::IsNullOrWhiteSpace($taskTarget)) { continue }
        $taskResolved = [IO.Path]::GetFullPath((Join-Path $taskMarkdown.DirectoryName $taskTarget))
        $taskLinkCount++
        if (-not $taskResolved.StartsWith($taskRepoRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            $taskErrors.Add("External local dependency: $($taskMarkdown.Name) -> $taskTarget")
        } elseif (-not (Test-Path -LiteralPath $taskResolved)) {
            $taskErrors.Add("Broken link: $($taskMarkdown.Name) -> $taskTarget")
        }
    }
}

foreach ($taskCodeDir in @('ArchiveTool', 'ArchiveToolCLR', 'ArchiveToolUI', 'ThirdParty', 'Test', 'example')) {
    if (Test-Path -LiteralPath (Join-Path $taskRepoRoot $taskCodeDir)) {
        $taskErrors.Add("Original project directory should not be in this branch: $taskCodeDir")
    }
}

if ($taskErrors.Count -gt 0) {
    foreach ($taskError in $taskErrors) { Write-Output "FAIL: $taskError" }
    exit 1
}
Write-Output "PASS: $($taskManifest.files.Count) imported file hashes; $taskLinkCount relative links; required context files; no original project code."
