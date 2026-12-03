#!/bin/bash
B=$1; cd "$B"; rm -f *.jpg
UA="Rede360VideoEdit/1.0 (one-off editing script; contact via commons)"
get(){ out=$1; name=$2
  for i in 1 2 3 4 5 6; do
    url="https://upload.wikimedia.org/wikipedia/commons/thumb/$(python3 -c "
import hashlib,urllib.parse,sys
n=sys.argv[1].replace(' ','_'); h=hashlib.md5(n.encode()).hexdigest(); q=urllib.parse.quote(n)
print(f'{h[0]}/{h[:2]}/{q}/1920px-{q}')" "$name")"
    code=$(curl -sS -L -A "$UA" -o "$out" -w "%{http_code}" "$url")
    if [ "$code" = 200 ] && file -b "$out" | grep -q JPEG; then echo "OK $out"; sleep 8; return; fi
    echo "retry $out $code"; rm -f "$out"; sleep $((20*i))
  done; echo "FAIL $out"; }
get gyn_aerea1.jpg "Capitais do Brasil - Capital Cities of Brazil - Goiânia-GO (36163987972).jpg"
get gyn_aerea2.jpg "Capitais do Brasil - Capital Cities of Brazil - Goiânia-GO (36196264211).jpg"
get gyn_landing.jpg "Landing in Goânia (15403519875).jpg"
get gyn_urbana.jpg "Cenas Urbanas de Goiânia.jpg"
get gyn_guindaste.jpg "Guindaste em Goiânia no ano de 2023.jpg"
get leste_univ.jpg "Setor Leste Universitário, Goiânia - GO, Brazil - panoramio.jpg"
get racks.jpg "Racks Amravati Data Center.jpg"
get nersc.jpg "Rear of rack at NERSC data center - closeup.jpg"
get lab.jpg "De La Salle University – Dasmariñas (DLSU–D) Information and Communications Technology Center (ICTC) laboratory room 203 (ICT203) — normal view.jpg"
get students.jpg "Gemini IT Specialist Engages Students in Computer Science Demo (Hilo-High-Zarman-Duke-1-CC).jpg"
echo DONE
