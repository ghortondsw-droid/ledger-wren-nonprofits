(function(){
  function track(path,title){if(window.goatcounter&&typeof window.goatcounter.count==='function'){window.goatcounter.count({path:path,title:title,event:true});}}
  document.addEventListener('click',function(e){
    var a=e.target.closest('a'); if(!a) return;
    var href=a.getAttribute('href')||'', slug=document.body.getAttribute('data-article-slug')||'articles-index';
    if(/gumroad\.com/.test(href)&&!/gumroad\.com\/library/.test(href)){track('event-article-'+slug+'-gumroad','Article Gumroad CTA: '+slug);}
    else if(/downloads\//.test(href)||/\.(pdf|docx|xlsx|zip)($|[?#])/i.test(href)){track('event-article-'+slug+'-download','Article download: '+slug);}
    else if(/gumroad\.com\/library/.test(href)){track('event-access-purchases','Access your purchases click');}
  },true);
})();
