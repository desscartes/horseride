// One verified meeting must not wait for every other provider to finish.
process.env.HORSERIDE_PROGRAM_ONLY='1';process.env.HORSERIDE_FORECAST_SPOOL='1';process.env.HORSERIDE_NO_LISTEN='1';process.env.HORSERIDE_FAST_PROGRAM='1';
import {mkdirSync,readFileSync,writeFileSync,unlinkSync} from 'node:fs';
import {isProcessRunning} from './process-liveness.mjs';
import {mergeCityProgram} from './city-program-merge.mjs';
const {readServedProgram,publishProgram}=await import('./served-program.mjs');
const [day,city]=process.argv.slice(2);
const previous=readServedProgram(day);
if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!previous?.meetings?.some(m=>m.city===city)||/[\\/]/.test(city))throw Error('Invalid known meeting');
mkdirSync('data/maintenance',{recursive:true});const lock='data/maintenance/program-city-'+day+'-'+city+'.lock';
try{const owner=JSON.parse(readFileSync(lock,'utf8'));if(isProcessRunning(owner.pid)){console.log(JSON.stringify({status:'city_refresh_already_running',city}));process.exit(0)}unlinkSync(lock)}catch(e){if(e.code!=='ENOENT')throw e}
writeFileSync(lock,JSON.stringify({pid:process.pid}),{flag:'wx'});
process.once('exit',()=>{try{const owner=JSON.parse(readFileSync(lock,'utf8'));if(owner.pid===process.pid)unlinkSync(lock)}catch{}});
const {buildFreshProgramPayload}=await import('./index.mjs');
const fresh=await buildFreshProgramPayload(new Date(day+'T12:00:00'),city);
if(fresh.source!=='tjk_csv'||fresh.races.some(r=>r.city!==city)||!fresh.races.length)throw Error('Fresh meeting source identity mismatch');
const old=readServedProgram(day);if(!old)throw Error('Full program snapshot missing');
publishProgram(day,mergeCityProgram(old,fresh,day,city));
console.log(JSON.stringify({status:'meeting_refreshed',city,fetchedAt:fresh.fetchedAt,races:fresh.races.length,otherMeetingsNotRestamped:true}));
process.exit(0);


