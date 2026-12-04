import importlib.util, pathlib, unittest

spec = importlib.util.spec_from_file_location('speech_review', pathlib.Path(__file__).with_name('local-speech-review.py'))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

ALIASES = {'Needles': 'Nidılz', 'Pimlico': 'Pimliko', 'Preakness': 'Priknıs', 'Fabius': 'Feybiyıs', 'Kentucky': 'Kentaki'}
SCRIPT = ('Yıl, bin dokuz yüz elli altı. Needles, Pimlico Hipodromu’nda yarıştı. Sonra Kentucky Derbisi’nde sondan ikinci sıraya düştü; '
          'yine de yarışı kazandı. İki hafta sonraki Preakness’te ise Fabius onu geçti. Needles, ardından Belmont’u da kazandı.')
# Typical small-model noise: foreign names and a suffix spelled differently, nothing missing.
NOISY = ('Yıl 1956. Niddles, Pimnico Hipodromunda yarıştı. Sonra kenteki derbisinde sondan ikinci sıraya düştü, '
         'yine de yarışı kazandı. 2 hafta sonraki Pirikniste ise Fabius onu geçti. Needles, ardından Belmontu da kazandı.')
PROTECTED = frozenset(review.norm(' '.join(ALIASES.values())))


def differences(heard):
    return review.compare(review.spoken_text(SCRIPT, ALIASES), review.spoken_text(heard, ALIASES), PROTECTED)['differences']


class SpeechGate(unittest.TestCase):
    def test_turkish_year_suffix_matches_asr_digits(self):
        self.assertEqual(review.norm('bin dokuz yüz elli yedide'), review.norm("1957'de"))
        self.assertEqual(review.norm('bin dokuz yüz altmış beşte'), review.norm("1965'te"))
        self.assertEqual(review.norm('bin dokuz yüz kırk beşin'), review.norm("1945'in"))
        self.assertEqual(review.norm('kariyerindeki üçüncü Derbi zaferi'), review.norm('kariyerindeki 3. Derbi zaferi'))
        self.assertEqual(review.norm('otuz bin'), review.norm('30 1000'))
        self.assertEqual(review.norm('otuz bin'), review.norm('30 bin'))

    def test_year_and_next_sentence_field_count_do_not_merge(self):
        self.assertEqual(review.norm('Yıl bin dokuz yüz elli altı. On dokuz tay.'), review.norm('Yıl 1956. 19 tay.'))
        self.assertNotEqual(review.norm('Yıl bin dokuz yüz elli altı. On dokuz tay.'), review.norm('Yıl 1975 tay.'))

    def test_asr_name_spelling_noise_is_tolerated_and_recorded(self):
        result = review.compare(review.spoken_text(SCRIPT, ALIASES), review.spoken_text(NOISY, ALIASES), PROTECTED)
        self.assertEqual(result['differences'], [])
        self.assertTrue(result['toleratedAsrVariants'])

    def test_wrong_year_is_not_tolerated(self):
        self.assertTrue(differences(NOISY.replace('1956', '1965')))

    def test_missing_sentence_is_not_tolerated(self):
        self.assertTrue(differences(NOISY.replace(' yine de yarışı kazandı.', '')))

    def test_wrong_event_is_not_tolerated(self):
        self.assertTrue(differences(NOISY.replace('Belmontu da kazandı', 'Santa Anita da kaybetti')))

    def test_swapped_winner_is_not_tolerated(self):
        self.assertTrue(differences(NOISY.replace('Fabius onu geçti', 'Needles onu geçti')))

    def test_loose_single_word_noise_is_limited_to_two_words(self):
        heard = NOISY.replace('sondan', 'bundan').replace('ikinci', 'ikisi').replace('düştü', 'dostu')
        self.assertTrue(differences(heard))

    def test_name_match_accepts_asr_spelling_but_not_absence(self):
        self.assertTrue(review.name_present('Pimliko', review.spoken_text(NOISY, ALIASES)))
        self.assertFalse(review.name_present('Pimliko', 'Baltimore hipodromunda yarıştı'))
        self.assertTrue(review.name_present('Bar Vilo', 'Barvilo kazandı'))
        self.assertFalse(review.name_present('Bar Vilo', 'Barvila kazandı'))

    def test_out_of_bounds_asr_tail_is_recorded_and_excluded(self):
        rows = [{'start': 29.9, 'end': 31.9, 'text': 'Altyazı M.K.'}, {'start': 28.0, 'end': 29.0, 'text': 'kaydı'}]
        valid, outside = review.bounded_segments(rows, 30.13)
        self.assertEqual([row['text'] for row in valid], ['kaydı'])
        self.assertEqual([row['text'] for row in outside], ['Altyazı M.K.'])
        self.assertEqual(valid[0]['end'], 29.0)

    def test_known_asr_name_spelling_maps_to_curated_pronunciation(self):
        aliases = {'Shoemaker': 'Şumeyker', 'Schumacher': 'Şumeyker'}
        self.assertEqual(review.spoken_text('Shoemaker', aliases), review.spoken_text('Schumacher', aliases))


if __name__ == '__main__':
    unittest.main()
