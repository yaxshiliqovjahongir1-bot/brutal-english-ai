const form=document.getElementById('chatForm');
const input=document.getElementById('prompt');
const messages=document.getElementById('messages');
const send=document.getElementById('send');
const errorBox=document.getElementById('error');
const level=document.getElementById('level');
const teacher=document.getElementById('teacher');
const language=document.getElementById('language');
function addMessage(text,who){
  const article=document.createElement('article'); article.className=`message ${who}`;
  const avatar=document.createElement('div'); avatar.className='avatar'; avatar.textContent=who==='user'?'YOU':'B';
  const bubble=document.createElement('div'); bubble.className='bubble';
  if(who==='bot'){const label=document.createElement('strong');label.textContent='BRUTAL ENGLISH AI';bubble.appendChild(label)}
  const p=document.createElement('p');p.textContent=text;bubble.appendChild(p);
  article.append(avatar,bubble);messages.appendChild(article);messages.scrollTop=messages.scrollHeight;
}
async function sendMessage(text){
  errorBox.hidden=true;addMessage(text,'user');send.disabled=true;
  const wait=document.createElement('div');wait.className='typing';wait.textContent='AI is analysing your answer… / AI javobingizni tahlil qilmoqda…';messages.appendChild(wait);messages.scrollTop=messages.scrollHeight;
  try{
    const res=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text,level:level.value,teacher_mode:teacher.value,explanation_language:language.value})});
    const data=await res.json();if(!res.ok)throw new Error(data.error||'Server error');
    addMessage(data.reply,'bot');speak(data.reply);
  }catch(e){errorBox.textContent='Ulanishda xatolik: '+e.message;errorBox.hidden=false}
  finally{wait.remove();send.disabled=false;input.focus()}
}
form.addEventListener('submit',e=>{e.preventDefault();const text=input.value.trim();if(!text)return;input.value='';sendMessage(text)});
document.querySelectorAll('.quick').forEach(b=>b.addEventListener('click',()=>{input.value=b.dataset.prompt;input.focus()}));

/* ---- Voice: speaking (mic) + spoken replies ---- */
const mic=document.getElementById('mic');
const voiceToggle=document.getElementById('voiceToggle');
let voiceOn=true;
voiceToggle.addEventListener('click',()=>{voiceOn=!voiceOn;voiceToggle.setAttribute('aria-pressed',voiceOn);voiceToggle.textContent='🔊 Voice reply: '+(voiceOn?'ON':'OFF');if(!voiceOn)speechSynthesis.cancel()});
function speak(text){
  if(!voiceOn||!('speechSynthesis' in window)||language.value==='Uzbek only')return;
  const clean=text.replace(/[*_#`>~]/g,'').replace(/\s+/g,' ').trim().slice(0,900);
  speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(clean);u.lang='en-US';u.rate=0.95;speechSynthesis.speak(u);
}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!SR){mic.disabled=true;mic.title='Brauzer ovozni tanimaydi (Chrome ishlating)'}
else{
  const rec=new SR();rec.lang='en-US';rec.interimResults=true;rec.continuous=false;
  let finalText='';
  rec.onstart=()=>{finalText='';mic.classList.add('listening');speechSynthesis.cancel()};
  rec.onresult=e=>{let t='';for(const r of e.results){t+=r[0].transcript;if(r.isFinal)finalText=t}input.value=t};
  rec.onerror=e=>{errorBox.textContent='Mikrofon xatosi: '+e.error+(e.error==='not-allowed'?' (mikrofonga ruxsat bering)':'');errorBox.hidden=false};
  rec.onend=()=>{mic.classList.remove('listening');const t=(finalText||input.value).trim();if(t){input.value='';sendMessage(t)}};
  mic.addEventListener('click',()=>{if(mic.classList.contains('listening')){rec.stop()}else{try{rec.start()}catch(_){}}});
}
