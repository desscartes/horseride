"""Rewrites the 1965 Kentucky Derby package into a sourced, specific story (verified 2026-11-14).

Run once; refuses to write unless the repository's story-review rules pass for the new narration.
"""
import importlib.util, json, pathlib

ROOT = pathlib.Path('D:/Apps/HorseRide/data/instagram')
PACK = ROOT / 'history-bank-kentucky-1965-shoemaker'
spec = importlib.util.spec_from_file_location('story_review', 'D:/Apps/HorseRide/server/history-story-review.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

KEEN = 'https://keenelandlibrary.omeka.net/exhibits/show/sc100bgs/item/653'
ARCH = 'https://archive.org/details/1965-05-03_The_Dominican_Revolt'
WIKI = 'https://en.wikipedia.org/wiki/Bill_Shoemaker'
WIKI_DERBY = 'https://en.wikipedia.org/wiki/1965_Kentucky_Derby'
NEWSREELS = 'https://www.archives.gov/research/motion-pictures/newsreels'

HOOK = 'bitiş çizgisini yanlış sanıp Kentucky Derbisi’ni kaybedebilir mi'
CONFLICT = 'Derbi’nin finişini erken sandı, üzengide doğruldu; atı o gün yarışı ikinci bitirdi'
TURN = 'bir hafta önce hazırlık yarışını kazanmıştı'
OUTCOME = 'Shoemaker bu kez kazandı; kariyerindeki üçüncü Derbi zaferini aldı'
NARRATION = (f'Churchill Downs’ta bir jokey, {HOOK}? Bill Shoemaker bunu yaşadı. '
             f'Bin dokuz yüz elli yedide, {CONFLICT}. '
             'Sekiz yıl sonra, bu kez bin dokuz yüz altmış beşte, Lucky Debonair’le yeniden Derbi’deydi. '
             f'Atı, {TURN}. {OUTCOME}. '
             'Gördüğünüz görüntüler, o yarışın gerçek haber filmi kaydı.')

CONTRACT = {
    'version': 'specific-reported-story-v1',
    'venue': {'name': 'Churchill Downs'},
    'dateSpoken': 'bin dokuz yüz altmış beşte',
    'protagonists': [{'name': 'Bill Shoemaker'}, {'name': 'Lucky Debonair'}],
    'hook': {'excerpt': HOOK, 'claimIds': ['hook']},
    'conflict': {'excerpt': CONFLICT, 'claimIds': ['conflict']},
    'turningPoint': {'excerpt': TURN, 'claimIds': ['turningPoint']},
    'outcome': {'excerpt': OUTCOME, 'claimIds': ['outcome']},
    'distinctiveDetail': {'excerpt': 'üzengide doğruldu', 'claimIds': ['conflict']},
    'claims': [
        {'id': 'hook', 'verified': True, 'sourceUrls': [WIKI],
         'fact': 'Bill Shoemaker 1957 Kentucky Derbisi’nde Gallant Man üzerindeyken bitiş çizgisini yanlış değerlendirdi.'},
        {'id': 'conflict', 'verified': True, 'sourceUrls': [WIKI],
         'fact': '1957 Derbisi’nde üzengide çok erken doğrulan Shoemaker, Bill Hartack’ın bindiği Iron Liege’in ardından ikinci oldu.'},
        {'id': 'turningPoint', 'verified': True, 'sourceUrls': [KEEN],
         'fact': 'Lucky Debonair, Shoemaker’ın bindiği favori olarak Derbi’den önceki hafta Blue Grass Stakes’i kazandı.'},
        {'id': 'outcome', 'verified': True, 'sourceUrls': [KEEN, WIKI, ARCH],
         'fact': 'Shoemaker 1965 Derbisi’ni Lucky Debonair ile kazandı; 1955 Swaps ve 1959 Tomy Lee zaferlerinden sonra üçüncü Derbi galibiyetiydi.'},
    ],
    'publishedCoverage': [
        {'url': KEEN, 'kind': 'institutional_history', 'reviewed': True,
         'reportedFact': 'Keeneland Kütüphanesi kaydı: Lucky Debonair Blue Grass’ı kazandı; Shoemaker’ın ertesi haftaki Derbi zaferi Swaps ve Tomy Lee’den sonra üçüncüsüydü.'},
    ],
}
PRONUNCIATIONS = {
    'Churchill Downs': 'Çörçil Davnz', 'Shoemaker': 'Şumeyker', 'Schumacher': 'Şumeyker',
    'Lucky Debonair': 'Laki Debonér', 'Leki de Bonnar ile': 'Laki Debonérle', 'Gallant Man': 'Gelınt Men',
    'Kentucky': 'Kentaki',
}
CAPTION = ('Anlatımın 1957 olayı ve Blue Grass bölümü biyografik geri plandır; film bu olayların görüntüsü olarak sunulmaz. '
           'Hareketli arşiv yalnız 1965 Kentucky Derbisi haber filmine aittir. Haber filmi Universal / Internet Archive, kamu malı kaydı; '
           'ilgili yarış dışındaki haberler kullanılmadı. Türkçe anlatım, kurgu ve altyazı özgündür. Orijinal ses veya müzik kullanılmadı.')

package = json.loads((PACK / 'story-package.json').read_text(encoding='utf-8-sig'))
episode = json.loads((PACK / 'episode.json').read_text(encoding='utf-8-sig'))
sources = [KEEN, ARCH, WIKI, WIKI_DERBY, NEWSREELS]
package.update(title='Bitiş çizgisini yanlış sanan jokey, Derbi’yi nasıl geri aldı?', sourceUrls=sources, captionNotes=CAPTION,
               narrationVariants=[NARRATION], editorialStory=CONTRACT)
episode.update(title=package['title'], narration=NARRATION, sources=sources, pronunciations=PRONUNCIATIONS)

result = review.assess(episode, package)
print(json.dumps({'status': result['status'], 'words': result['wordCount'], 'reasons': result['reasons']}, ensure_ascii=False))
if result['status'] != 'story_rules_passed':
    raise SystemExit(2)
for name, value in (('story-package.json', package), ('episode.json', episode)):
    (PACK / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
(PACK / 'narration.txt').write_text(NARRATION, encoding='utf-8')
print('written')
