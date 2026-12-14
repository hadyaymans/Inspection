set -e
cd /tmp/claude-1000/s/521223089386/scratchpad/build
F=/home/hady/benches/inspection/apps/inspection/docs/presentation/Inspection_Management_System_Presentation.pptx
NODE_PATH=$PWD/node_modules node build.js
venv/bin/python rtl.py $F
venv/bin/python /home/hady/.claude/skills/synced/4b5e13fb-9178-46ef-8e5e-0df5d2f3409b_4f2a9b6e-b899-4bc9-b5c0-ad7325280e4c/pptx/scripts/office/validate.py $F
W=/mnt/c/Users/DEG3~1/AppData/Local/Temp/insp_qa
rm -f $W/png/*; cp $F $W/deck.pptx
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w $W/render.ps1)"
/home/hady/benches/inspection/env/bin/python sheet.py
