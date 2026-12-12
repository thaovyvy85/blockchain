const solc=require(process.argv[2]+'/node_modules/solc'); const fs=require('fs');
const src=fs.readFileSync(process.argv[3],'utf8'); const out=solc.compile({sources:{'c.sol':src}},1);
if(out.errors) console.error(out.errors.join('\n'));
for(const k of Object.keys(out.contracts)){ const c=out.contracts[k]; fs.writeFileSync(process.argv[4]+'/'+k.replace('c.sol:','')+'.bin',c.bytecode); console.log(k,c.bytecode.length); }
