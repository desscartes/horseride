import {localDay} from './maintenance-policy.mjs';
import {DatabaseSync} from 'node:sqlite';
import {publishProgram,readServedProgram} from './served-program.mjs';
const day=process.argv[2];if(!/^\d{4}-\d{2}-\d{2}$/.test(day))throw Error('Invalid date');
const previous=readServedProgram(day);if(previous&&!previous.modelPending){console.log('Existing completed program preserved');process.exit(0)}
const d=new DatabaseSync(process.env.HORSERIDE_DB||'data/horseride.sqlite',{readOnly:true});
const rows=d.prepare(`SELECT r.city,r.race_no AS raceNo,r.time,r.type,r.distance,r.surface,r.conditions,r.fetched_at AS fetchedAt,e.horse_no AS horseNo,h.name,e.age,e.sire,e.dam,e.weight,e.jockey,e.trainer,e.start_number AS start,e.last_six AS lastSix,e.days_since_race AS daysSinceRace,e.best_time_seconds AS bestTimeSeconds FROM races r JOIN race_entries e ON e.race_id=r.id JOIN horses h ON h.id=e.horse_id WHERE r.date=? ORDER BY r.city,r.race_no,e.horse_no`).all(day);
if(!rows.length)throw Error('No current stored entries');
const races=new Map();for(const x of rows){const k=x.city+':'+x.raceNo;if(!races.has(k))races.set(k,{city:x.city,no:x.raceNo,time:x.time,type:x.type,distance:x.distance,surface:x.surface,conditions:x.conditions,rankingSource:'pending_model_enrichment',horses:[]});const {horseNo,name,age,sire,dam,weight,jockey,trainer,start,lastSix,daysSinceRace,bestTimeSeconds}=x;races.get(k).horses.push({no:horseNo,name,age,sire,dam,weight,jockey,trainer,start,lastSix,daysSinceRace,bestTimeSeconds,independentScore:null,probability:null})}
const fetchedAt=rows.map(x=>x.fetchedAt).sort()[0];if(!Number.isFinite(Date.parse(fetchedAt))||localDay(new Date(fetchedAt))!==day)throw Error('Stored source not fetched on requested day');
const meetings=[...new Set(rows.map(x=>x.city))].map(city=>({city,foreign:!['İstanbul','Adana','Ankara','İzmir','Bursa','Elazığ','Diyarbakır','Şanlıurfa','Kocaeli','Antalya'].includes(city)}));
publishProgram(day,{date:day,city:'Tüm program',source:'stored_program_pending_ranking',fetchedAt,races:[...races.values()],meetings,providerUrls:[],failures:[],model:null,modelPending:true,recovery:'Current stored official entries only; no inferred ranking'});d.close();console.log(JSON.stringify({races:races.size,meetings:meetings.length,modelPending:true}));
