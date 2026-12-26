const $=i=>document.getElementById(i),t=$("t"),h=$("h"),f=$("f")
const show=()=>{h.textContent=t.value+"\n";t.style.height="auto";t.style.height=t.scrollHeight+"px"}
const fade=()=>{const x=+f.value;h.style.fontVariationSettings=`"HELP" ${x}`;f.style.setProperty("--v",x+"%");$("n").textContent=x>96?"All":x>38?"Fewer":x>3?"Gray and bold only":"None"}
const kind=()=>{const ipa=$("kind").querySelector(":checked").value;$("box").classList.toggle("ipa",ipa);f.step=ipa?100:1;fade()}
$("kind").onchange=kind;t.oninput=show;f.oninput=fade;onresize=show;document.fonts.ready.then(show);show();kind()
$("go").onclick=e=>{e.preventDefault();$("try").scrollIntoView();t.focus({preventScroll:true});t.select()}
for(const b of $("more").children)b.onclick=()=>{t.value=b.textContent;show()}
