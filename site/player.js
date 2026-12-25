{
const $=i=>document.getElementById(i)
const film=$("film"),clock=x=>Math.floor(x/60)+":"+String(Math.floor(x%60)).padStart(2,"0")
const go=()=>{film.classList.add("on");v.paused||v.ended?v.play():v.pause()}
const state=()=>{const p=!v.paused&&!v.ended;film.classList.toggle("playing",p);$("icon").setAttribute("d",p?"M0 0h3.4v12H0zM6.6 0H10v12H6.6z":"M0 0l10 6-10 6z");$("word").textContent=p?"Pause":v.ended?"Play again":"Play"}
const move=()=>{const n=v.duration||51.4;$("seek").value=v.currentTime;$("seek").style.setProperty("--v",v.currentTime/n*100+"%");$("time").textContent=film.classList.contains("on")?clock(Math.max(0,n-v.currentTime)):"0:51"}
$("play").onclick=v.onclick=()=>{go();$("play").blur()}
v.onplay=v.onpause=v.onended=state;v.onloadedmetadata=()=>{state();move()}
let frame
const tick=()=>{cancelAnimationFrame(frame);move();if(!v.paused)frame=requestAnimationFrame(tick)}
v.onplaying=tick;v.onseeked=v.ontimeupdate=move
$("seek").oninput=e=>{v.currentTime=+e.target.value}
const said=$("said"),words=v.textTracks[0]
const speak=()=>{said.textContent=[...words.activeCues||[]].map(x=>x.text).join(" ")}
words.mode="hidden";words.oncuechange=speak
const place=()=>{document.fullscreenElement?film.append(said):film.after(said)}
$("cc").onclick=()=>{said.hidden=!said.hidden;$("cc").setAttribute("aria-pressed",!said.hidden);speak()}
$("full").onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else if(film.requestFullscreen)film.requestFullscreen();else{words.mode=said.hidden?"hidden":"showing";v.webkitEnterFullscreen()}}
v.addEventListener("webkitendfullscreen",()=>{words.mode="hidden"})
document.onfullscreenchange=()=>{const full=document.fullscreenElement;$("full").textContent=full?"Exit full screen":"Full screen";place()}
}
