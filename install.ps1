# Install the sidebyside + report skills into ~/.claude/skills/
$ErrorActionPreference = "Stop"

$src  = Join-Path $PSScriptRoot "skills"
$dest = if ($env:CLAUDE_SKILLS_DIR) { $env:CLAUDE_SKILLS_DIR } else { Join-Path $env:USERPROFILE ".claude\skills" }

New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($skill in @("sidebyside", "report")) {
    Write-Host "Installing $skill -> $dest\$skill"
    $target = Join-Path $dest $skill
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    Copy-Item -Recurse (Join-Path $src $skill) $target
}

Write-Host ""
Write-Host "Done. Installed to $dest"
Write-Host "Next: pip install -r requirements.txt   (PyMuPDF, python-docx, Pillow)"
Write-Host "Then restart Claude Code and run /sidebyside or /report."
