Set-Location "$PSScriptRoot\.."
$folder='var/models/tiny'
New-Item -ItemType Directory -Force $folder | Out-Null
foreach($file in 'config.json','tokenizer.json','vocabulary.txt','model.bin'){
 curl.exe -fsSL --retry 2 "https://huggingface.co/Systran/faster-whisper-tiny/resolve/main/$file" -o "$folder/$file.part"
 if($LASTEXITCODE){throw 'Model download failed'}
 Move-Item -Force "$folder/$file.part" "$folder/$file"
}
