"""Build and validate the source-backed 1945 Narragansett Park story package."""
import importlib.util
import json
from pathlib import Path

ROOT = Path('D:/Apps/HorseRide/data/instagram')
PACKAGE_DIR = ROOT / 'history-bank-narragansett-1945-return'
REVIEWER = Path('D:/Apps/HorseRide/server/history-story-review.py')
ARCHIVE = 'https://archive.org/details/1945-05-14_Beaten_Nazis_Sign_Historic_Surrender'
NEW_YORK_TIMES = 'https://www.nytimes.com/1945/05/13/archives/bar-willow-first-at-narragansett-as-racing-resumes-30000-fans-are.html'
NARA = 'https://www.archives.gov/research/motion-pictures/newsreels'

HOOK = 'bir yarış pisti savaştan sonra yeniden açıldığında tribünlere kaç kişi döner'
CONFLICT = 'Bu açılış, savaş yıllarındaki aranın ardından geldi'
TURN = 'Haber filmindeki kalabalık otuz bin kişiydi'
OUTCOME = 'ilk koşusunu Bar Willow kazandı'
NARRATION = (
    f'Bir yarış pisti savaştan sonra yeniden açıldığında tribünlere kaç kişi döner? '
    '12 Mayıs 1945’te Narragansett Park’ta yarışlar yeniden başladı. '
    'Yarışın dönüşü, Narragansett’in kalabalığıyla yeniden buluşmasıydı. '
    f'{TURN}. {CONFLICT}. Rhode Island’daki o günün {OUTCOME}. '
    'Tribündekiler yalnız bir yarışı değil, yarış günlerinin dönüşünü izliyordu. '
    'Gördüğünüz görüntüler güncel yarış değil; Universal haber filminde kayda geçen '
    '1945 Narragansett Park yarış günüdür.'
)
SOURCES = [ARCHIVE, NEW_YORK_TIMES, NARA]
STORY = {
    'version': 'specific-reported-story-v1',
    'venue': {'name': 'Narragansett Park'},
    'dateSpoken': '12 Mayıs 1945’te',
    'protagonists': [{'name': 'Bar Willow'}, {'name': 'Narragansett Park'}],
    'hook': {'excerpt': HOOK, 'claimIds': ['hook']},
    'conflict': {'excerpt': CONFLICT, 'claimIds': ['conflict']},
    'turningPoint': {'excerpt': TURN, 'claimIds': ['crowd']},
    'outcome': {'excerpt': OUTCOME, 'claimIds': ['outcome']},
    'distinctiveDetail': {'excerpt': 'otuz bin kişiydi', 'claimIds': ['crowd']},
    'claims': [
        {
            'id': 'hook', 'verified': True,
            'fact': '1945’te Narragansett Park’ta yarışların dönüş günü 30.000 seyirciyi çekti.',
            'sourceUrls': [ARCHIVE, NEW_YORK_TIMES],
        },
        {
            'id': 'conflict', 'verified': True,
            'fact': 'Narragansett Park’ta at yarışları savaş yıllarındaki aranın ardından Mayıs 1945’te yeniden başladı.',
            'sourceUrls': [ARCHIVE, NEW_YORK_TIMES],
        },
        {
            'id': 'crowd', 'verified': True,
            'fact': 'Universal haber filmi açıklaması Narragansett Park’a 30.000 seyircinin geldiğini bildiriyor; 13 Mayıs 1945 tarihli gazete haberi açılış gününü doğruluyor.',
            'sourceUrls': [ARCHIVE, NEW_YORK_TIMES],
        },
        {
            'id': 'outcome', 'verified': True,
            'fact': '13 Mayıs 1945 tarihli New York Times haberi Bar Willow’un Narragansett’te ilk koşuyu kazandığını bildiriyor.',
            'sourceUrls': [NEW_YORK_TIMES, ARCHIVE],
        },
    ],
    'publishedCoverage': [{
        'url': NEW_YORK_TIMES,
        'kind': 'contemporary_report',
        'reviewed': True,
        'reportedFact': '13 Mayıs 1945 tarihli New York Times haberi Narragansett Park’ta yarışların dönüşünü, 30.000 seyirciyi ve Bar Willow’un ilk koşudaki galibiyetini kayda geçiriyor.',
    }],
}

spec = importlib.util.spec_from_file_location('story_review', REVIEWER)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

package_path = PACKAGE_DIR / 'story-package.json'
episode_path = PACKAGE_DIR / 'episode.json'
package = json.loads(package_path.read_text(encoding='utf-8-sig'))
episode = json.loads(episode_path.read_text(encoding='utf-8-sig'))
package.update(
    title='Yarışlar dönünce 30 bin kişi Narragansett Park’a geldi',
    sourceUrls=SOURCES,
    narrationVariants=[NARRATION],
    editorialStory=STORY,
)
episode.update(
    title=package['title'],
    narration=NARRATION,
    sources=SOURCES,
    pronunciations={'Narragansett Park': 'Narağanset Park', 'Bar Willow': 'Bar Vilo'},
)

result = review.assess(episode, package)
print(json.dumps(result, ensure_ascii=False))
if result['status'] != 'story_rules_passed':
    raise SystemExit(2)
package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding='utf-8')
episode_path.write_text(json.dumps(episode, ensure_ascii=False, indent=2), encoding='utf-8')
print('written')