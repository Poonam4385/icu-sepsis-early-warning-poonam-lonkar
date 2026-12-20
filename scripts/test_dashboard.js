const fs=require('fs'),dom={}
global.document={getElementById:id=>dom[id]??={value:id=='hour'?24:5,selectedIndex:0,scrollIntoView(){}}}
let src=fs.readFileSync('dashboard/ICU_Monitor.html','utf8').split('<script>')[1].split('</script>')[0]
eval(src.replace(/init\(\)\s*$/,`init().then(()=>{console.log($('cards').innerHTML);show(0); console.log($('detail').innerHTML.slice(0,260));$('hour').value=12;$('thr').value=10;render();console.log($('cards').innerHTML)})`))
