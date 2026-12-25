const v=document.getElementById("v"),dark=matchMedia("(prefers-color-scheme:dark)"),file=v.canPlayType("application/vnd.apple.mpegurl")?"/film.m3u8":".mp4"
const dress=()=>{const x=dark.matches?"-dark":"",at=v.currentTime,on=!v.paused&&!v.ended;v.poster=`poster${x}.png`;v.src=`film${x}${file}`;if(at){v.currentTime=at;if(on)v.play().catch(()=>{})}}
dress();dark.onchange=dress
