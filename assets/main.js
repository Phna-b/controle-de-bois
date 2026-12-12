new MutationObserver(carbonize).observe(document.body,{childList:true,subtree:true});
const contentBeforeInfo=content;content=function(){hideDashboardTip();contentBeforeInfo();let root=$('body');if(!root)return;if(page==='dashboard'){decorateDashboardDetails(root);layoutDashboard(root);}else decorateInfoBlocks(root)};render();
