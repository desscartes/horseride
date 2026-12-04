# Fixed-target, read-only remote verification. This script NEVER deletes a post.
$ErrorActionPreference='Stop';$token=$null;$headers=$null;$phase='initial'
Import-Module (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1')
$root='D:\Apps\HorseRide\data\instagram';$dir=Join-Path $root 'history-daily-2026-11-24-gazi-1929-narrated-documents';$proofPath=Join-Path $dir 'removal-verification.json'
function Save-Proof($v){$v|ConvertTo-Json -Depth 8|Set-Content -LiteralPath ($proofPath+'.tmp') -Encoding UTF8;Move-Item -LiteralPath ($proofPath+'.tmp') -Destination $proofPath -Force}
try{
 $oldPath=Join-Path $root 'gazi-photo-story-2026-11-23-family\publication.json';$old=Get-Content -LiteralPath $oldPath -Raw -Encoding UTF8|ConvertFrom-Json
 if($old.mediaId -ne '17993774034096988' -or $old.permalink -ne 'https://www.instagram.com/p/DgFkhE3CmKS/'){throw 'Unexpected rejected media identity'}
 $phase='credential';$secure=ConvertTo-SecureString ([IO.File]::ReadAllText((Join-Path $env:LOCALAPPDATA 'HorseRide\Instagram\user-token.dpapi')))
 $token=[Net.NetworkCredential]::new('',$secure).Password;$headers=@{Authorization=('Bearer '+$token)}
 $phase='account';$account=Invoke-RestMethod -Uri 'https://graph.facebook.com/v26.0/17841441483231653?fields=id,username' -Headers $headers -TimeoutSec 30
 if($account.username -ne 'ganyan_zekasi'){throw 'Account identity mismatch'}
 $phase='list';$list=Invoke-RestMethod -Uri 'https://graph.facebook.com/v26.0/17841441483231653/media?fields=id,permalink,timestamp&limit=100' -Headers $headers -TimeoutSec 30
 if(@($list.data|Where-Object {$_.id -eq $old.mediaId}).Count){Save-Proof @{status='waiting_for_user_removal';checkedAt=[datetime]::UtcNow.ToString('o');oldMediaId=$old.mediaId;oldPermalink=$old.permalink;deletePermissionAvailable=$false};Write-Output 'waiting_for_user_removal';exit 0}
 if(-not @($list.data).Count){throw 'Empty response is not proof of removal'}
 $phase='exact_media';$gone=$false
 try{$null=Invoke-RestMethod -Uri 'https://graph.facebook.com/v26.0/17993774034096988?fields=id,permalink' -Headers $headers -TimeoutSec 30}catch{$e=$null;if($_.ErrorDetails.Message){try{$e=$_.ErrorDetails.Message|ConvertFrom-Json}catch{}};if($e.error.code -eq 100 -and $e.error.error_subcode -eq 33){$gone=$true}else{
 $uiPath=Join-Path $dir 'ui-unavailable-proof.json';$ui=$null
 if(Test-Path -LiteralPath $uiPath){$ui=Get-Content -LiteralPath $uiPath -Raw -Encoding UTF8|ConvertFrom-Json}
 if($ui -and $ui.unavailable -eq $true -and $ui.mediaId -eq $old.mediaId -and $ui.permalink -eq $old.permalink -and ([datetimeoffset]::UtcNow-[datetimeoffset]::Parse($ui.recordedAt)).TotalSeconds -lt 7200){$gone=$true}else{throw 'Ambiguous target response'}
}}
 if(-not $gone){Save-Proof @{status='target_absent_from_list_but_still_retrievable';checkedAt=[datetime]::UtcNow.ToString('o');oldMediaId=$old.mediaId};Write-Output 'removal_not_confirmed';exit 0}
 $prior=$null;if(Test-Path -LiteralPath $proofPath){$prior=Get-Content -LiteralPath $proofPath -Raw -Encoding UTF8|ConvertFrom-Json}
 $first=$prior.firstAbsenceAt
 if(-not $first){Save-Proof @{status='confirming_absence';firstAbsenceAt=[datetime]::UtcNow.ToString('o');checkedAt=[datetime]::UtcNow.ToString('o');oldMediaId=$old.mediaId};Write-Output 'confirming_absence';exit 0}
 if(([datetimeoffset]::UtcNow-[datetimeoffset]::Parse($first)).TotalSeconds -lt 60){Write-Output 'confirming_absence';exit 0}
 $backup=Join-Path $root 'gazi-photo-story-2026-11-23-family\publication.before-verified-removal.json';if(-not(Test-Path -LiteralPath $backup)){Copy-Item -LiteralPath $oldPath -Destination $backup}
 $old.status='removed_by_user_request';$old|Add-Member removedAt ([datetime]::UtcNow.ToString('o')) -Force;$old|Add-Member removalEvidence 'Exact user-rejected media absent from account and absent on two successful account-list checks >=60 seconds apart, corroborated by exact-ID unavailability or fresh authenticated exact-URL unavailable observation; worker performed no deletion' -Force
 $old|ConvertTo-Json -Depth 8|Set-Content -LiteralPath ($oldPath+'.tmp') -Encoding UTF8;Move-Item -LiteralPath ($oldPath+'.tmp') -Destination $oldPath -Force
 Save-Proof @{status='removal_verified';firstAbsenceAt=$first;checkedAt=[datetime]::UtcNow.ToString('o');oldMediaId=$old.mediaId;workerDeletedMedia=$false};Write-Output 'removal_verified'
}catch{Save-Proof @{status='verification_failed';checkedAt=[datetime]::UtcNow.ToString('o');errorType=$_.Exception.GetType().Name;phase=$phase;errorCode=$_.FullyQualifiedErrorId;workerDeletedMedia=$false};Write-Output 'verification_failed';exit 1}finally{$token=$null;$headers=$null;$phase='initial';$secure=$null}
