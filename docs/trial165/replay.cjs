const root="../../skills/loop/router_v2/",t=require(root+"tests/test_partial_recovery");
(async()=>{for(let [tag,path] of [["B","../../../deskb/skills/loop/router_v2/"],["C",root]]){
for(let mode of ["blocked","throw"]){
try{console.log(JSON.stringify({tag,mode,result:await t.scenario(require(path+"legion_host").legionHost,require(path+"natural_host").naturalHost,mode)}))}
catch(e){console.log(tag,mode,e.message)}
}}})();
