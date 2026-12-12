(function(){try{var m=localStorage.getItem('controle-de-bois.theme')||'light';document.documentElement.dataset.theme=(m==='dark'||m==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light'}catch(e){document.documentElement.dataset.theme='light'}})();

document.documentElement.dataset.carbonTheme=document.documentElement.dataset.theme==='dark'?'g100':'g10';
