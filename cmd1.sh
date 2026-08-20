
for i in *.m4a; do ffmpeg -nostdin -i "$i" "${i/m4a/mp3}"; done;

