export default function home({parentElement, setTriggerValue}) {
  const root = parentElement.querySelector('#lens-home');
  if (!root) return;
  const one = sel => root.querySelector(sel);
  const many = sel => root.querySelectorAll(sel);
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const modal = one('dialog');
  const menu = one('.menu');
  const nav = one('nav');
  const top = one('#top');
  const guide = one('#guide');
  const cards = one('#features');
  const controller = new AbortController();
  const events = {signal:controller.signal};
  many('.feature').forEach(item=>item.addEventListener('pointermove',e=>{
    const rect=item.getBoundingClientRect();
    item.style.setProperty('--x',(e.clientX-rect.left)+'px');
    item.style.setProperty('--y',(e.clientY-rect.top)+'px');
  },events));
  const closeMenu = () => {
    nav.classList.remove('shown');
    menu.setAttribute('aria-expanded','false');
  };
  function showDemo(index) {
    one('#sample').hidden = false;
    one('#launch').hidden = true;
    many('article').forEach((article,i)=>article.hidden = i !== index);
    many('.tabs button').forEach((btn,i)=>btn.setAttribute('aria-pressed', String(index===i)));
    if(!modal.open) modal.showModal();
  }
  function go(target) {
    const section = one('#'+target);
    section.scrollIntoView({behavior:motion.matches?'instant':'smooth', block:'start'});
    section.tabIndex=-1;
    section.focus({preventScroll:true});
  }
  root.addEventListener('click', e=>{
    const button = e.target.closest('button');
    if (button===menu) {
      menu.setAttribute('aria-expanded',String(nav.classList.toggle('shown')));
      return;
    }
    closeMenu();
    if(e.target===modal || button===one('.close')) modal.close();
    if (!button) return;
    const {open,to,demo} = button.dataset;
    if (to) go(to);
    if (demo!==undefined) showDemo(Number(demo));
    if (open) {
      if (setTriggerValue) {
        modal.close();
        root.classList.add('opening');
        button.classList.add('opening');
        setTriggerValue('route',open);
      } else {
        one('#sample').hidden=true;
        one('#launch').hidden=false;
        if(!modal.open) modal.showModal();
      }
    }
  },events);
  root.addEventListener('keydown',e=>{if(e.key==='Escape') closeMenu()},events);
  const size = new ResizeObserver(()=>{
    top.style.setProperty('--cards-h', cards.offsetHeight+'px');
  });
  size.observe(cards);
  const reveal = new IntersectionObserver(entries=>{
    if(entries[0].isIntersecting) guide.classList.add('visible');
  },{threshold:0.07});
  guide.classList.add('ready');
  reveal.observe(guide);
  const scroller=root.closest('[data-testid="stMain"]') ||
    root.getRootNode().host?.closest('[data-testid="stMain"]') || window;
  let frame;
  function paint(){
    frame=0;
    const y = Math.max(0,-top.getBoundingClientRect().top);
    const current=guide.getBoundingClientRect().top<innerHeight*.68?'guide':
      cards.getBoundingClientRect().top<innerHeight*.54?'features':'top';
    nav.querySelectorAll('button').forEach(b=>{
      if (b.dataset.to===current) b.setAttribute('aria-current','location');
      else b.removeAttribute('aria-current');
    });
    const shift = motion.matches || root.clientWidth<721?0:Math.min(36,y*.08);
    top.style.setProperty('--drift',shift+'px');
  }
  const update=()=>{if(!frame) frame=requestAnimationFrame(paint)};
  scroller.addEventListener('scroll',update,{...events,passive:true});
  window.addEventListener('resize',update,events);
  motion.addEventListener('change',update,events);
  paint();
  return ()=>{controller.abort();size.disconnect();reveal.disconnect();cancelAnimationFrame(frame)};
}
