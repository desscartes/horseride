import {parseWeight,parseRaceTime} from './data-quality.mjs'
import {sixLegOrdinals} from './six-leg-starts.mjs'
import {marketOrdinals} from '../src/data/officialMarkets.js'
import {parseRacePrizes} from './race-prizes.mjs'
// Source validation only: identical CSV parsing to index.mjs, no model/DB import.
function finishCsvRace(race){return race}
function normalizeDateToken(value) {
  const match = String(value || '').match(/(\d{2})[./-](\d{2})[./-](\d{4})/)
  if (!match) return null
  return `${match[3]}-${match[2]}-${match[1]}`
}

function extractMeetingDate(cells) {
  for (const cell of cells) {
    const normalized = normalizeDateToken(cell)
    if (normalized) return normalized
  }
  return null
}

function extractRaceHeader(cells) {
  for (let index = 0; index < cells.length; index += 1) {
    const cell = cells[index]
    const match = String(cell || '').match(/(?:^|.*\s)(\d+)\.\s*Ko[sş]u\b[^;]*?(\d{1,2}[.:]\d{2})/i)
    if (!match) continue
    return {
      no: Number(match[1]),
      time: match[2].replace(':', '.'),
      detailsIndex: index,
    }
  }
  return null
}

function extractDistance(cells, startIndex = 0) {
  return cells.slice(startIndex).find((cell) => /\b\d{3,4}\s*m\b/i.test(cell)) || ''
}

function extractSurface(cells, startIndex = 0) {
  return cells.slice(startIndex).find((cell) => /^(Çim|Kum|Sentetik)$/i.test(cell)) || ''
}

function findCsvColumn(cells, label) {
  const normalizeHeader = (value) => normalizeText(value).replace(/ı/g, 'i').replace(/[^a-z0-9]/g, '')
  const target = normalizeHeader(label)
  return cells.findIndex((cell) => normalizeHeader(cell) === target)
}

function normalizeText(value) {
  return String(value || '')
    .toLocaleLowerCase('tr-TR')
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
}

function parseNumber(value) {
  const cleaned = String(value || '').replace(/[^0-9,.-]/g, '').replace(',', '.')
  const number = Number.parseFloat(cleaned)
  return Number.isFinite(number) ? number : null
}

function parseAgf(value) {
  const match = String(value || '').match(/%\s*(\d+(?:[.,]\d+)?)/)
  if (!match) return null
  const share = Number.parseFloat(match[1].replace(',', '.'))
  return Number.isFinite(share) && share >= 0 && share <= 100 ? share : null
}

function parseTime(value) {
  return parseRaceTime(value)
}

function parseCsv(text) {
  const lines = text.replace(/^\uFEFF/, '').split(/\r?\n/)
  const races = []
  let current = null
  let readingHorses = false
  let meetingDate = null
  let horseHeaderSeen = false
  let horseColumns = null

  for (const line of lines) {
    const cells = line.split(';').map((cell) => cell.trim())
    meetingDate ||= extractMeetingDate(cells)
    const raceHeader = extractRaceHeader(cells)
    if (raceHeader) {
      if (current) races.push(finishCsvRace(current))
      const metadataCells = cells.slice(raceHeader.detailsIndex + 1).filter(Boolean)
      current = {
        no: raceHeader.no,
        time: raceHeader.time,
        venue: raceHeader.detailsIndex > 0 ? cells[0] || '' : '',
        type: metadataCells[0] || '',
        conditions: metadataCells.slice(0, 6).join(' · '),
        distance: extractDistance(metadataCells) || metadataCells[3] || '',
        surface: extractSurface(metadataCells) || metadataCells[4] || '',
        horses: [],
      }
      readingHorses = false
      horseColumns = null
      continue
    }
    if (!current) continue
    const sixLegs=sixLegOrdinals(line,1+races.filter(r=>r.sixLegStarts?.length).length)
    if(sixLegs.length)current.sixLegStarts=[...new Set([...(current.sixLegStarts||[]),...sixLegs])]
    const fiveLegs=marketOrdinals(line,5,1+races.filter(r=>r.fiveLegStarts?.length).length)
    if(fiveLegs.length)current.fiveLegStarts=[...new Set([...(current.fiveLegStarts||[]),...fiveLegs])]
    if (/^1\.\)/.test(cells[0])) {const prizes=parseRacePrizes(cells);if(prizes.length)current.prizeMoney={source:'official_tjk_csv',prizes};continue}
    if (cells[0] === 'At No') {
      readingHorses = true
      horseHeaderSeen = true
      horseColumns = {
        headers: cells.map((value, index) => value || `column_${index + 1}`),
        no: findCsvColumn(cells, 'At No'),
        name: findCsvColumn(cells, 'At İsmi'),
        age: findCsvColumn(cells, 'Yaş'),
        sire: findCsvColumn(cells, 'Orijin(Baba)'),
        dam: findCsvColumn(cells, 'Orijin(Anne)'),
        weight: findCsvColumn(cells, 'Kilo'),
        jockey: findCsvColumn(cells, 'Jokey Adı'),
        agf: findCsvColumn(cells, 'AGF'),
        owner: findCsvColumn(cells, 'Sahip Adı'),
        trainer: findCsvColumn(cells, 'Antrenör Adı'),
        start: findCsvColumn(cells, 'St'),
        lastSix: findCsvColumn(cells, 'Son 6 Yarış'),
        daysSinceRace: findCsvColumn(cells, 'KGS'),
        bestTime: findCsvColumn(cells, 'EnİyiDerece'),
      }
      continue
    }
    if (!readingHorses || !/^\d+$/.test(cells[0])) continue

    const read = (column) => horseColumns[column] >= 0 ? cells[horseColumns[column]] || '' : ''
    const name = read('name') || 'Bilinmeyen at'

    current.horses.push({
      no: Number(read('no')),
      name,
      age: read('age'),
      sire: read('sire'),
      dam: read('dam'),
      weight: parseWeight(read('weight')),
      jockey: read('jockey') || 'Bilinmiyor',
      marketShare: parseAgf(read('agf')),
      owner: read('owner'),
      trainer: read('trainer'),
      start: parseNumber(read('start')),
      lastSix: read('lastSix'),
      daysSinceRace: parseNumber(read('daysSinceRace')),
      bestTimeSeconds: parseTime(read('bestTime')),
      outOfRace: /\(\s*koşmaz\s*\)/i.test(name),
      sourceData: { headers: horseColumns.headers, values: cells },
    })
  }
  if (current) races.push(finishCsvRace(current))
  return { meetingDate, races, horseHeaderSeen }
}
export {parseCsv as parseRevalidationCsv}

export const sourceParserBasisSha256='168e934c94881de4c0585407353c8fd9abd82c940ec7188c8c661d564f735653'
