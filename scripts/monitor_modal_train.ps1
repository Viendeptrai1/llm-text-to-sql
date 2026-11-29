[CmdletBinding()]
param(
    [string]$RunId = "20261124T080437815915Z-e465ccb5726243e3bbbea63fc0bf7d5f",
    [string]$AttemptId = "20261124T080437815859Z-f24b9db247e74705b63946e9e25a44ad",
    [string]$Python = "D:\vits-envs\train-cpu\Scripts\python.exe",
    [int]$IntervalSeconds = 15,
    [switch]$Once
)

$ErrorActionPreference = "Continue"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Python executable not found: $Python"
}

$env:MODAL_PROFILE = "huynghiem"
$runRemotePath = "/training/vibird-vi/qwen2.5-coder-7b/$RunId"
$stepsRemotePath = "$runRemotePath/attempts/$AttemptId/steps.jsonl"
$evalRemotePath = "$runRemotePath/attempts/$AttemptId/eval_loss.jsonl"
$pythonCode = @'
import json
import modal
import sys

volume = modal.Volume.from_name('vits-sft-runs', environment_name='main')

def latest(path):
    data = b''.join(volume.read_file(path)).decode('utf-8')
    rows = []
    for line in data.splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows[-1] if rows else None


run = json.loads(b''.join(volume.read_file(sys.argv[3] + '/run.json')))
print(json.dumps({
    'step': latest(sys.argv[1]),
    'evaluation': latest(sys.argv[2]),
    'total_steps': run['config']['schedule']['total_optimizer_updates'],
}))
'@

$lastStep = -1
$lastEvalStep = -1
do {
    $output = & $Python -c $pythonCode $stepsRemotePath $evalRemotePath $runRemotePath 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        Write-Warning (($output | Out-String).Trim())
        if ($Once) { exit $exitCode }
        Start-Sleep -Seconds $IntervalSeconds
        continue
    }

    $jsonLine = $output |
        ForEach-Object { "$($_)".Trim() } |
        Where-Object { $_.StartsWith("{") } |
        Select-Object -Last 1
    if (-not $jsonLine) {
        Write-Warning "Modal returned no JSON records."
    } else {
        $payload = $jsonLine | ConvertFrom-Json
        $latest = $payload.step
        if ($null -eq $latest) {
            Write-Host "No optimizer-step record yet."
        } elseif ($latest.global_step -ne $lastStep) {
            "{0} | step {1}/{8} | epoch {2:N3} | train_loss {3:N5} | lr {4:E3} | grad_norm {5:N4} | tokens/s {6:N0} | step_s {7:N2}" -f `
                (Get-Date -Format "HH:mm:ss"),
                $latest.global_step,
                $latest.epoch,
                $latest.train_loss,
                $latest.learning_rate_used,
                $latest.grad_norm_pre_clip,
                $latest.tokens_per_s,
                $latest.step_time_s,
                $payload.total_steps
            $lastStep = $latest.global_step
        } else {
            "{0} | waiting; latest step {1}/{2}" -f (Get-Date -Format "HH:mm:ss"), $lastStep, $payload.total_steps
        }

        $evaluation = $payload.evaluation
        if ($null -ne $evaluation -and $evaluation.global_step -ne $lastEvalStep) {
            "    TUNE | step {0} | epoch {1:N3} | eval_loss {2:N6} | {3} | {4:N0} samples | {5:N1}s" -f `
                $evaluation.global_step,
                $evaluation.epoch,
                $evaluation.eval_loss,
                $evaluation.reason,
                $evaluation.n,
                $evaluation.duration_s
            $lastEvalStep = $evaluation.global_step
        }
    }

    if (-not $Once) { Start-Sleep -Seconds $IntervalSeconds }
} while (-not $Once)

