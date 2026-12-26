(() => {
  const root = document.querySelector('[data-bhagavatam-reader]');
  if (!root) return;

  const canto = Number(root.dataset.canto);
  const status = root.querySelector('[data-bhagavatam-status]');
  const host = root.querySelector('[data-bhagavatam-host]');
  if (!host) return;
  const titleNode = root.querySelector('[data-bhagavatam-chapter-title]') ||
    root.closest('article')?.querySelector('[data-bhagavatam-chapter-title]');
  const heroTitle = root.querySelector('.gita-hero h1') ||
    root.closest('article')?.querySelector('.gita-hero h1');
  root.querySelector('[data-bhagavatam-chapters]')?.remove();
  const chapterShells = new Map();
  const chapterLoadStates = new Map();
  let chapterObserver = null;
  let chapterPumpFrame = 0;
  let readerManifest = null;
  let readerConfig = null;
  const textCache = new Map();
  const jsonCache = new Map();
  const devanagariDigits = new Map(Object.entries({
    '०':'0','१':'1','२':'2','३':'3','४':'4','५':'5','६':'6','७':'7','८':'8','९':'9'
  }));
  const independentVowels = new Map(Object.entries({
    'अ':'a','आ':'ā','इ':'i','ई':'ī','उ':'u','ऊ':'ū','ऋ':'ṛ','ॠ':'ṝ','ऌ':'ḷ',
    'ए':'e','ऐ':'ai','ओ':'o','औ':'au'
  }));
  const vowelMarks = new Map(Object.entries({
    'ा':'ā','ि':'i','ी':'ī','ु':'u','ू':'ū','ृ':'ṛ','ॄ':'ṝ','ॢ':'ḷ',
    'े':'e','ै':'ai','ो':'o','ौ':'au'
  }));
  const consonants = new Map(Object.entries({
    'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ṅ','च':'c','छ':'ch','ज':'j','झ':'jh','ञ':'ñ',
    'ट':'ṭ','ठ':'ṭh','ड':'ḍ','ढ':'ḍh','ण':'ṇ','त':'t','थ':'th','द':'d','ध':'dh','न':'n',
    'प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'v',
    'श':'ś','ष':'ṣ','स':'s','ह':'h','ळ':'ḷ'
  }));

  // Fill only verse-script fields left blank in the pinned English mirror.
  const devanagariOverrides = {"1.16.25":"इदं ममाचक्ष्व तवाधि-मूलं\nवसुन्धरे येन विकर्शितासि ।\nकालेन वा ते बलिनां बलीयसा\nसुरार्चितं किं हृतम् अम्ब सौभगम् ॥","2.8.8":"आसीद् यद्-उदरात् पद्मं लोक-संस्थान-लक्षणम् ।\nयावान् अयं वै पुरुष इयत्तावयवैः पृथक् ।\nतावान् असाव् इति प्रोक्तः संस्थावयववान् इव ॥","3.30.27":"कृन्तनं चावयवशो गजादिभ्यो भिदापनम् ।\nपातनं गिरिशृङ्गेभ्यो रोधनं चाम्बुगर्तयोः ॥","10.42.22":"तयोस् तद् अद्भुतं वीर्यं निशाम्य पुर-वासिनः ।\nतेजः प्रागल्भ्यं रूपं च मेनिरे विबुधोत्तमौ ॥","11.7.1":"यद् आत्थ मां महा-भाग तच् चिकीर्षितम् एव मे ।\nब्रह्मा भवो लोक-पालाः स्वर्-वासं मेऽभिकाङ्क्षिणः ॥"};

  function setStatus(message, error) {
    if (!status) return;
    status.textContent = message;
    status.classList.toggle('sb-status-error', Boolean(error));
  }

  function pad(number) {
    return String(number).padStart(2, '0');
  }

  function toAsciiDigits(value) {
    return Array.from(String(value || '')).map((ch) => devanagariDigits.get(ch) || ch).join('');
  }

  function rawUrl(path, rootPath, commit) {
    return 'https://raw.githubusercontent.com/vishvAsa/purANam_vaiShNavam/' +
      commit + '/' + rootPath + '/' + path;
  }

  async function fetchText(url) {
    if (!textCache.has(url)) {
      const request = fetch(url, { mode: 'cors', cache: 'force-cache' })
        .then((response) => {
          if (!response.ok) throw new Error(response.status + ' ' + response.statusText);
          return response.text();
        })
        .catch((error) => {
          textCache.delete(url);
          throw error;
        });
      textCache.set(url, request);
    }
    return textCache.get(url);
  }

  async function fetchJson(url) {
    if (!jsonCache.has(url)) {
      const request = fetch(url, { mode: 'cors', cache: 'force-cache' })
        .then((response) => {
          if (!response.ok) throw new Error(response.status + ' ' + response.statusText);
          return response.json();
        })
        .catch((error) => {
          jsonCache.delete(url);
          throw error;
        });
      jsonCache.set(url, request);
    }
    return jsonCache.get(url);
  }

  function devanagariToIast(input) {
    const chars = Array.from(String(input || '').normalize('NFC'));
    let output = '';
    for (let index = 0; index < chars.length; index += 1) {
      const ch = chars[index];
      const next = chars[index + 1];
      if (consonants.has(ch)) {
        output += consonants.get(ch);
        if (next === '्') index += 1;
        else if (vowelMarks.has(next)) {
          output += vowelMarks.get(next);
          index += 1;
        } else output += 'a';
        continue;
      }
      if (independentVowels.has(ch)) { output += independentVowels.get(ch); continue; }
      if (vowelMarks.has(ch)) { output += vowelMarks.get(ch); continue; }
      if (devanagariDigits.has(ch)) { output += devanagariDigits.get(ch); continue; }
      if (ch === 'ं') { output += 'ṃ'; continue; }
      if (ch === 'ः') { output += 'ḥ'; continue; }
      if (ch === 'ँ') { output += 'm̐'; continue; }
      if (ch === 'ऽ') { output += '’'; continue; }
      if (ch === '।') { output += '|'; continue; }
      if (ch === '॥') { output += '||'; continue; }
      if (ch === '़' || ch === '्') continue;
      output += ch;
    }
    return output
      .replace(/\s+\|\|/g, ' ||')
      .replace(/\s+\|/g, ' |')
      .replace(/[ \t]+\n/g, '\n')
      .trim();
  }

  function iastToDevanagari(input) {
    const vowels = {a:'अ',ā:'आ',i:'इ',ī:'ई',u:'उ',ū:'ऊ',ṛ:'ऋ',ṝ:'ॠ',ḷ:'ऌ',ḹ:'ॡ',e:'ए',ai:'ऐ',o:'ओ',au:'औ'};
    const consonants = {kh:'ख',gh:'घ',ṅ:'ङ',ch:'छ',jh:'झ',ñ:'ञ',ṭh:'ठ',ṭ:'ट',ḍh:'ढ',ḍ:'ड',ṇ:'ण',th:'थ',dh:'ध',ph:'फ',bh:'भ',ś:'श',ṣ:'ष',k:'क',g:'ग',c:'च',j:'ज',t:'त',d:'द',n:'न',p:'प',b:'ब',m:'म',y:'य',r:'र',l:'ल',v:'व',s:'स',h:'ह'};
    const matras = {a:'',ā:'ा',i:'ि',ī:'ी',u:'ु',ū:'ू',ṛ:'ृ',ṝ:'ॄ',ḷ:'ॢ',ḹ:'ॣ',e:'े',ai:'ै',o:'ो',au:'ौ'};
    const marks = {'ṃ':'ं','ṁ':'ं','ḥ':'ः','m̐':'ँ','’':'ऽ',"'":'ऽ'};
    const convertWord = (word) => {
      let output = '';
      let index = 0;
      let afterConsonant = false;
      while (index < word.length) {
        const two = word.slice(index, index + 2);
        const one = word[index];
        if (marks[two]) { output += marks[two]; index += 2; continue; }
        if (marks[one]) { output += marks[one]; index += 1; continue; }
        const consonant = consonants[two] ? two : (consonants[one] ? one : '');
        if (consonant) {
          if (afterConsonant) output += '्';
          output += consonants[consonant];
          index += consonant.length;
          afterConsonant = true;
          continue;
        }
        const vowel = vowels[two] ? two : (vowels[one] ? one : '');
        if (vowel) {
          output += afterConsonant ? matras[vowel] : vowels[vowel];
          index += vowel.length;
          afterConsonant = false;
          continue;
        }
        output += one;
        index += 1;
        afterConsonant = false;
      }
      return output;
    };
    const normalized = String(input || '').normalize('NFC').toLocaleLowerCase();
    return convertWord(normalized)
      .replace(/\|\s*\|/gu, '॥')
      .replace(/\|/gu, '।');
  }

  function stripInlineMarkdown(text) {
    return String(text || '')
      .replace(/\[\^[^\]]+\]/g, '')
      .replace(/\\([\\*_{}\[\]()#+\-.!])/g, '$1')
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
      .replace(/\*\*([^*]+)\*\*/g, '$1')
      .replace(/__([^_]+)__/g, '$1')
      .replace(/\*([^*\n]+)\*/g, '$1')
      .replace(/_([^_\n]+)_/g, '$1')
      .replace(/<[^>]+>/g, '')
      .replace(/^\s*>\s?/gm, '')
      .replace(/>/g, '')
      .replace(/\\/g, '')
      .replace(/\*/g, '')
      .trim();
  }

  function cleanBlock(text) {
    return stripInlineMarkdown(text)
      .replace(/[ \t]+\n/g, '\n')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
  }

  function cleanLines(text) {
    return String(text || '')
      .split(/\n/)
      .map((line) => stripInlineMarkdown(line.replace(/[ \t]+$/g, '').trim()))
      .filter(Boolean);
  }

  function sectionBlock(body, heading) {
    const marker = '### ' + heading;
    const startMarker = body.indexOf(marker);
    if (startMarker < 0) return '';
    const contentStart = body.indexOf('\n', startMarker + marker.length) + 1;
    const nextHeading = body.indexOf('\n### ', contentStart);
    const nextText = body.indexOf('\n## ', contentStart);
    const stops = [nextHeading, nextText].filter((value) => value >= 0);
    const contentEnd = stops.length ? Math.min.apply(null, stops) : body.length;
    return body.slice(contentStart, contentEnd).trim();
  }

  function frontmatterTitle(markdown) {
    const match = String(markdown || '').match(/title\s*=\s*"([^"]+)"/i);
    return match ? match[1].replace(/^\d+\s+/, '').trim() : '';
  }

  function parseEnglish(markdown) {
    const entries = [];
    const headingPattern = /^##\s+Texts?\s+(\d+)(?:\s*[-–—]\s*(\d+))?\s*$/gmi;
    const headings = Array.from(String(markdown || '').matchAll(headingPattern));
    headings.forEach((match, index) => {
      const start = Number(match[1]);
      const end = Number(match[2] || match[1]);
      const bodyStart = match.index + match[0].length;
      const bodyEnd = index + 1 < headings.length ? headings[index + 1].index : markdown.length;
      const body = markdown.slice(bodyStart, bodyEnd);
      entries.push({
        start,
        end,
        devanagari: cleanLines(sectionBlock(body, 'Devanagari')),
        transliteration: cleanLines(sectionBlock(body, 'Verse text')),
        synonyms: cleanBlock(sectionBlock(body, 'Synonyms')),
        translation: cleanBlock(sectionBlock(body, 'Translation'))
      });
    });
    return { title: frontmatterTitle(markdown), entries };
  }

  function translationParagraphs(entry) {
    const source = Array.isArray(entry.translations) && entry.translations.length
      ? entry.translations
      : String(entry.translation || '').split(/\n{2,}/);
    return source.map((value) => String(value || '').trim()).filter(Boolean);
  }

  function mergeEnglishRecords(records, start, end) {
    const translations = records.flatMap(translationParagraphs);
    return {
      start,
      end,
      devanagari: records.flatMap((entry) => entry.devanagari || []),
      transliteration: records.flatMap((entry) => entry.transliteration || []),
      synonyms: records.map((entry) => String(entry.synonyms || '').trim()).filter(Boolean).join('; '),
      translation: translations.join('\n\n'),
      translations
    };
  }

  function shiftEnglishRecord(entry, offset) {
    return { ...entry, start: entry.start + offset, end: entry.end + offset };
  }

  function findEnglishRecord(entries, start, end) {
    return entries.find((entry) => entry.start === start && entry.end === end) || null;
  }

  // The pinned English mirror groups verses differently from the pinned Śrīdhara witness in 1.6 and 1.11. Normalize those ranges before matching source-keyed commentary and glosses.
  function alignCanto1EnglishEntries(entries, chapter) {
    if (chapter === 6) {
      const verse12 = findEnglishRecord(entries, 12, 12);
      const verse13 = findEnglishRecord(entries, 13, 13);
      const verse15 = findEnglishRecord(entries, 14, 14);
      const verse16 = findEnglishRecord(entries, 15, 15);
      if (!verse12 || !verse13 || !verse15 || !verse16) {
        throw new Error('Unexpected English source ranges for ŚB 1.6; source alignment was not applied.');
      }
      const merged = new Set([verse12, verse13, verse15, verse16]);
      return entries
        .filter((entry) => !merged.has(entry))
        .map((entry) => entry.start >= 16 ? shiftEnglishRecord(entry, 1) : entry)
        .concat(
          mergeEnglishRecords([verse12, verse13], 12, 14),
          mergeEnglishRecords([verse15, verse16], 15, 16)
        )
        .sort((a, b) => a.start - b.start || a.end - b.end);
    }

    if (chapter === 11) {
      const verses10and11 = findEnglishRecord(entries, 10, 10);
      const verse16 = findEnglishRecord(entries, 15, 15);
      const verses17and18 = findEnglishRecord(entries, 16, 17);
      if (!verses10and11 || !verse16 || !verses17and18) {
        throw new Error('Unexpected English source ranges for ŚB 1.11; source alignment was not applied.');
      }
      const merged = new Set([verses10and11, verse16, verses17and18]);
      const aligned = entries
        .filter((entry) => !merged.has(entry))
        .map((entry) => entry.start >= 11 ? shiftEnglishRecord(entry, 1) : entry);
      aligned.push({
        ...verses10and11,
        end: 11,
        translations: translationParagraphs(verses10and11)
      });
      aligned.push(mergeEnglishRecords([
        shiftEnglishRecord(verse16, 1),
        shiftEnglishRecord(verses17and18, 1)
      ], 16, 18));
      return aligned.sort((a, b) => a.start - b.start || a.end - b.end);
    }

    return entries;
  }

  // The pinned English mirror splits source verse 2.9.11 across Texts 11 and 12.
  // Merge those two halves, then align Texts 13–46 to source verses 2.9.12–2.9.45.
  function alignCanto2EnglishEntries(entries, chapter) {
    if (chapter !== 9) return entries;
    const firstHalf = findEnglishRecord(entries, 11, 11);
    const secondHalf = findEnglishRecord(entries, 12, 12);
    const finalText = findEnglishRecord(entries, 46, 46);
    if (!firstHalf || !secondHalf || !finalText || entries.length !== 46) {
      throw new Error('Unexpected English source ranges for ŚB 2.9; source alignment was not applied.');
    }
    const merged = new Set([firstHalf, secondHalf]);
    const mergedVerse = mergeEnglishRecords([firstHalf, secondHalf], 11, 11);
    const synonymParts = [firstHalf.synonyms, secondHalf.synonyms]
      .map((value) => String(value || '').trim().replace(/[.;]\s*$/, ''))
      .filter(Boolean);
    mergedVerse.synonyms = synonymParts.length ? synonymParts.join('; ') + '.' : '';
    const aligned = entries
      .filter((entry) => !merged.has(entry))
      .map((entry) => entry.start >= 13 ? shiftEnglishRecord(entry, -1) : entry)
      .concat(mergedVerse)
      .sort((a, b) => a.start - b.start || a.end - b.end);
    if (aligned.length !== 45 || aligned.some((entry, index) =>
      entry.start !== index + 1 || entry.end !== index + 1)) {
      throw new Error('ŚB 2.9 source alignment did not produce verses 1–45 exactly once.');
    }
    return aligned;
  }

  function isCommentatorAttribution(text) {
    return /(?:Śrīdhara|Sridhara)(?:\s+Svāmī)?\s+(?:says|asks)\b|joint\s+[^.!?]{0,100}\bnote\s+says\b/i.test(String(text || ''));
  }

  function isNoCommentaryMarker(value) {
    return /^\s*न\s+(?:(?:कतमेन(?:ापि)?)\s+)?व्याख्यातम्\s*[।.。]?\s*$/.test(String(value || ''));
  }

  function readerVerseRange(targetCanto, targetChapter, startValue, endValue) {
    const start = Number(startValue);
    const end = Number(endValue);
    // In the pinned 11.23 witness, markers 35+ run one label ahead of the
    // English mirror. The second source marker 42 is already canonical 42.
    const offset = targetCanto === 11 && targetChapter === 23 && start >= 35 ? -1 : 0;
    return { start: start + offset, end: end + offset };
  }

  function parseEnglishCommentary(data, targetCanto, targetChapter) {
    return Array.isArray(data && data.entries)
      ? data.entries
        .filter((entry) => Number(entry.canto) === targetCanto && Number(entry.chapter) === targetChapter)
        .map((entry) => {
          const range = readerVerseRange(targetCanto, targetChapter, entry.start, entry.end);
          return {
            start: range.start,
            end: range.end,
            text: String(entry.text || '').trim()
          };
        })
        .filter((entry) => entry.text && !/^Śrīdhara Svāmī does not (?:explain this verse here|provide a separate explanatory block for (?:this verse|these verses) in the pinned Sanskrit file)\.?$/i.test(entry.text) && !isCommentatorAttribution(entry.text))
      : [];
  }

  function commentaryForRange(entries, start, end) {
    return entries
      .filter((entry) => entry.end >= start && entry.start <= end)
      .map((entry) => entry.text)
      .join('\n\n')
      .trim();
  }

  function parseSridhara(markdown, targetCanto, targetChapter) {
    const entries = [];
    const markerPattern = /(?:^|\n)\s*(?:\[\^[^\]]+\]\s*)?\*{0,2}॥\s*\*{0,2}([०-९]+)\s*\.\s*([०-९]+)\s*\.\s*([०-९]+)(?:\s*[-–—]\s*([०-९]+))?\s*\*{0,2}॥\s*\*{0,2}/g;
    // The corpus uses both the older “श्रीधर-स्वामी” label and the abbreviated “श्रीधरः” label.
    const labelPattern = /\*{0,2}श्रीधर(?:-स्वामी|ः)?(?:\s*,[^*\\n]+)?(?:\s*\([^*\\n]+\))?\s*[:：-]\s*\*{0,2}/;
    let sourceText = String(markdown || '');
    // A few Vasuki headings split Markdown emphasis inside the verse marker
    // (for example, “३.१२।**५”); normalize only those delimiters for parsing.
    sourceText = sourceText
      .replace(/(॥\s*[०-९]+\s*\.\s*[०-९]+)\s*।\s*\*{1,2}\s*([०-९]+)/g, '$1.$2')
      .replace(/(॥\s*[०-९]+\s*\.\s*[०-९]+)\s*\*{1,2}\s*।\s*\*{1,2}\s*([०-९]+)/g, '$1.$2')
      .replace(/(॥\s*[०-९]+\s*\.\s*[०-९]+\s*\.\s*[०-९]+(?:\s*[-–—]\s*[०-९]+)?)\s*\*{1,2}\s*॥/g, '$1 ॥')
      .replace(/॥\s*\*{1,2}([०-९]+\s*\.\s*[०-९]+\s*\.\s*[०-९]+(?:\s*[-–—]\s*[०-९]+)?)\*{1,2}\s*॥/g, '॥ $1 ॥');
    const markers = Array.from(sourceText.matchAll(markerPattern));
    let canto11Chapter23Verse42Seen = 0;

    markers.forEach((marker, index) => {
      const markerCanto = Number(toAsciiDigits(marker[1]));
      const markerChapter = Number(toAsciiDigits(marker[2]));
      const sourceStart = Number(toAsciiDigits(marker[3]));
      const sourceEnd = Number(toAsciiDigits(marker[4] || marker[3]));
      if (markerCanto !== targetCanto || markerChapter !== targetChapter) return;
      // The pinned VishvAsa file has a one-verse editorial numbering shift
      // after its 1.16.12 block: its markers 13+ match Vedabase 12+.
      // Canto 11, chapter 22 keeps its independently checked 36–38 correction.
      // In chapter 23, source markers 35+ are one ahead of the mirror; the
      // repeated source marker 42 is split by source order across mirror 41–42.
      let sourceOffset = markerCanto === 1 && markerChapter === 16 && sourceStart >= 13 ? -1
        : markerCanto === 11 && markerChapter === 22 && sourceStart >= 36 && sourceStart <= 38 ? 1
        : 0;
      if (markerCanto === 11 && markerChapter === 23 && sourceStart >= 35) {
        sourceOffset = -1;
        if (sourceStart === 42 && sourceEnd === 42) {
          sourceOffset = canto11Chapter23Verse42Seen === 0 ? -1 : 0;
          canto11Chapter23Verse42Seen += 1;
        }
      }
      const start = sourceStart + sourceOffset;
      const end = sourceEnd + sourceOffset;

      const segmentStart = marker.index + marker[0].length;
      const segmentEnd = index + 1 < markers.length ? markers[index + 1].index : sourceText.length;
      const segment = sourceText.slice(segmentStart, segmentEnd);
      const labelMatch = segment.match(labelPattern);
      if (!labelMatch) return;

      let commentary = segment.slice((labelMatch.index || 0) + labelMatch[0].length);
      // Some source files place an underscore divider between the label and the
      // actual Bhāvārtha-dīpikā text. Remove only that leading divider so the
      // first Śrīdhara block is not mistaken for an empty commentary segment.
      commentary = commentary.replace(/^\s*_{4,}\s*/, '');
      const stops = [
        commentary.search(/\n_{4,}/),
        commentary.search(/\n[-—]{12,}/),
        commentary.search(/(?:^|\n|॥)\s*\*{0,2}(?:श्रीधर(?:-स्वामी|ः)?|दिग्दर्शिनी|वंशीधर|वशिधर|श्रीनाथ|सनातन|जीव-?गोस्वामी|विश्वनाथ|बलदेव|मध्वाचार्य)/
        )
      ].filter((value) => value >= 0);
      if (stops.length) commentary = commentary.slice(0, Math.min.apply(null, stops));
      const text = cleanBlock(commentary);
      // A combined author line can end with “न व्याख्यातम्।”;
      // that is an explicit absence of Śrīdhara commentary, not source text.
      if (/^न\s+(?:कतमेनापि\s+)?व्याख्यातम्/.test(text)) return;
      if (text && text.replace(/[+\s]/g, '') !== '') entries.push({ start, end, text, sourceAvailable: true });
    });
    return entries;
  }

  function parseLocalSridhara(data, targetCanto, targetChapter) {
    return Object.values(data && data.entries ? data.entries : {})
      .filter((entry) => entry && entry.source_available && String(entry.sanskrit || '').trim() && !isNoCommentaryMarker(String(entry.sanskrit || '')))
      .map((entry) => {
        const range = readerVerseRange(targetCanto, targetChapter, entry.start, entry.end);
        return {
          start: range.start,
          end: range.end,
          text: String(entry.sanskrit).trim(),
          sourceAvailable: true,
          wordForWord: Array.isArray(entry.word_for_word) ? entry.word_for_word : [],
          transliteration: Array.isArray(entry.transliteration)
            ? entry.transliteration.join('\\n')
            : devanagariToIast(entry.sanskrit)
        };
      });
  }

  function parseLocalCommentary(data, targetCanto, targetChapter) {
    const sourceEntries = Array.isArray(data && data.entries)
      ? data.entries
      : Object.values(data && data.entries ? data.entries : {});
    return sourceEntries
      .filter((entry) => entry &&
        Number(entry.canto) === targetCanto &&
        Number(entry.chapter) === targetChapter)
      .map((entry) => {
        const sanskrit = String(entry.sanskrit || '').trim();
        const literal = String(entry.literal_english || '').trim();
        const range = readerVerseRange(targetCanto, targetChapter, entry.start, entry.end);
        const generatedPlaceholder = /contextual literal sense of|generic filler|translation pending|to be translated|placeholder(?:\s+(?:commentary|translation|gloss))?/i.test(literal) ||
          /^literal rendering:/i.test(literal);
        const commentatorAttribution = isCommentatorAttribution(literal);
        const noCommentary = (targetCanto !== 10 && entry.source_available === false && entry.source_gap !== true) ||
          isNoCommentaryMarker(sanskrit) ||
          /^no commentary[.]?$/i.test(literal);
        const sourceGap = entry.source_gap === true ||
          (targetCanto !== 10 && entry.source_available === false && !noCommentary);
        const translationUnavailable = !noCommentary && !sourceGap &&
          (entry.commentary_translation_status === 'not-yet-translated' ||
            !literal || generatedPlaceholder || commentatorAttribution);
        return {
          start: range.start,
          end: range.end,
          text: noCommentary || sourceGap || generatedPlaceholder || commentatorAttribution ? '' : literal,
          noCommentary,
          sourceGap,
          translationUnavailable
        };
      })
      .filter((entry) => Number.isFinite(entry.start) && Number.isFinite(entry.end) &&
        (entry.text || entry.noCommentary || entry.sourceGap || entry.translationUnavailable));
  }

  function commentaryStatusForRange(entries, start, end) {
    const matching = entries.filter((entry) => entry.end >= start && entry.start <= end);
    if (matching.some((entry) => entry.noCommentary)) return 'no-commentary';
    if (matching.some((entry) => entry.sourceGap)) return 'source-gap';
    if (matching.some((entry) => entry.translationUnavailable)) return 'translation-unavailable';
    return 'english-rendering-unavailable';
  }

  function parseLocalWordForWord(data, targetCanto, targetChapter) {
    const sourceEntries = Array.isArray(data && data.entries)
      ? data.entries
      : Object.values(data && data.entries ? data.entries : {});
    return sourceEntries
      .filter((entry) => entry &&
        (entry.canto == null || Number(entry.canto) === targetCanto) &&
        (entry.chapter == null || Number(entry.chapter) === targetChapter) &&
        (Array.isArray(entry.word_for_word) || Array.isArray(entry.pairs)))
      .map((entry) => {
        const sourcePairs = Array.isArray(entry.word_for_word) ? entry.word_for_word : entry.pairs;
        const range = readerVerseRange(targetCanto, targetChapter, entry.start, entry.end);
        return {
          start: range.start,
          end: range.end,
          pairs: sourcePairs
            .filter((pair) => Array.isArray(pair) && pair.length >= 2 && pair[0] && pair[1] && !/contextual literal sense of|generic filler|translation pending|to be translated|placeholder(?:\s+(?:gloss|translation|commentary))?|^no commentary\.?$/i.test(String(pair[1])) && !isNoCommentaryMarker(String(pair[1])))
            .map((pair) => [String(pair[0]), String(pair[1])])
        };
      });
  }

  function wordForWordForRange(entries, start, end) {
    const pairs = [];
    entries
      .filter((entry) => entry.end >= start && entry.start <= end)
      .sort((a, b) => a.start - b.start || a.end - b.end)
      .forEach((entry) => entry.pairs.forEach((pair) => pairs.push(pair)));
    return pairs;
  }

  function appendLines(target, text, italic) {
    const lines = String(text || '').split(/\n/).map((line) => line.trim()).filter(Boolean);
    lines.forEach((line, index) => {
      if (index) target.appendChild(document.createElement('br'));
      const node = italic ? document.createElement('em') : document.createElement('span');
      node.textContent = line;
      target.appendChild(node);
    });
  }

  function appendSynonyms(target, text) {
    const items = String(text || '')
      .split(/\s*;\s*/)
      .map((item) => item.trim())
      .filter(Boolean);
    items.forEach((item, index) => {
      if (index) target.appendChild(document.createTextNode('; '));
      const separator = item.search(/\s+[—–-]\s+/);
      if (separator < 1) {
        target.appendChild(document.createTextNode(item));
        return;
      }
      const key = document.createElement('strong');
      key.textContent = item.slice(0, separator).trim();
      const gloss = item.slice(separator).trim();
      target.append(key, document.createTextNode(' ' + gloss));
    });
  }

  function appendWordForWordPairs(target, pairs) {
    pairs.forEach((pair, index) => {
      if (index) target.appendChild(document.createTextNode('; '));
      const key = document.createElement('strong');
      key.textContent = pair[0];
      target.append(key, document.createTextNode(' — ' + pair[1]));
    });
  }

  function makeWordForWordParagraph(pairs) {
    const paragraph = document.createElement('p');
    paragraph.className = 'gita-wfw-list';
    appendWordForWordPairs(paragraph, pairs);
    return paragraph;
  }

  function makeDualSection(label, className, body) {
    const section = document.createElement('div');
    section.className = 'gita-dual-section ' + className;
    const heading = document.createElement('div');
    heading.className = 'gita-dual-label';
    heading.textContent = label;
    section.append(heading, body);
    return section;
  }

  function makeParagraph(text, options) {
    const settings = options || {};
    const paragraph = document.createElement('p');
    if (settings.className) paragraph.className = settings.className;
    if (settings.lang) paragraph.lang = settings.lang;
    if (settings.italic) {
      const emphasis = document.createElement('em');
      appendLines(emphasis, text, false);
      paragraph.appendChild(emphasis);
    } else {
      appendLines(paragraph, text, false);
    }
    return paragraph;
  }

  function makeEmptyParagraph(text) {
    const paragraph = document.createElement('p');
    paragraph.className = 'gita-dual-empty';
    paragraph.textContent = text;
    return paragraph;
  }

  function makeDetails(label, sections) {
    const details = document.createElement('details');
    details.className = 'spoiler fh-spoiler';
    const summary = document.createElement('summary');
    summary.textContent = label;
    const reveal = document.createElement('div');
    reveal.className = 'spoiler-body fh-spoiler-body';
    (sections || []).forEach((section) => reveal.appendChild(section));
    details.append(summary, reveal);
    return details;
  }

  function sridharaForRange(entries, start, end, chapter) {
    return entries
      .filter((entry) => entry.end >= start && entry.start <= end)
      .map((entry) => {
        const label = entry.start === entry.end
          ? String(canto) + '.' + chapter + '.' + entry.start
          : String(canto) + '.' + chapter + '.' + entry.start + '–' + entry.end;
        return label + '\n' + entry.text;
      })
      .join('\n\n')
      .trim();
  }

  function verseId(chapter, entry) {
    return 'sb-' + canto + '-' + chapter + '-' + entry.start +
      (entry.end !== entry.start ? '-' + entry.end : '');
  }

  function renderVerse(chapter, entry, sridharaEntries, commentaryEntries, wordForWordEntries, localCommentaryEntries) {
    const wrapper = document.createElement('div');
    const chapterOneVerse = canto === 1 && chapter === 1;
    wrapper.className = 'fh-verse-block' + (chapterOneVerse ? ' fh-chapter-one-verse' : '');

    const range = entry.start === entry.end ? String(entry.start) : entry.start + '–' + entry.end;
    const id = verseId(chapter, entry);
    if (chapterOneVerse) {
      const verseTitle = document.createElement('h3');
      verseTitle.className = 'fh-verse-title';
      verseTitle.textContent = 'ŚB ' + canto + '.' + chapter + '.' + range;
      wrapper.appendChild(verseTitle);
    }
    const sourceIast = entry.transliteration.join('\n');
    const devanagariText = entry.devanagari.join('\n') ||
      devanagariOverrides[canto + '.' + chapter + '.' + entry.start] ||
      iastToDevanagari(sourceIast);

    const figure = document.createElement('figure');
    figure.className = 'quote quote-scripture fh-verse';
    figure.id = id;
    figure.setAttribute('aria-label', 'Śrīmad Bhāgavatam ' + canto + '.' + chapter + '.' + range);

    const blockquote = document.createElement('blockquote');

    const original = document.createElement('div');
    original.className = chapterOneVerse
      ? 'q-original fh-devanagari-source'
      : 'q-original';
    original.lang = 'sa-Deva';
    const originalText = document.createElement('p');
    appendLines(originalText, devanagariText, false);
    original.appendChild(originalText);

    const transliterationText = sourceIast || (devanagariText ? devanagariToIast(devanagariText) : '');
    const transliteration = document.createElement('div');
    transliteration.className = 'q-translit';
    transliteration.lang = 'sa-Latn';
    const transliterationParagraph = document.createElement('p');
    appendLines(transliterationParagraph, transliterationText, false);
    transliteration.appendChild(transliterationParagraph);

    const translation = document.createElement('div');
    translation.className = 'q-translation';
    const translationLabel = document.createElement('p');
    translationLabel.className = 'fh-section-label';
    translationLabel.textContent = 'Translation';
    translation.appendChild(translationLabel);
    const translations = translationParagraphs(entry);
    if (translations.length) {
      translations.forEach((text) => {
        const paragraph = document.createElement('p');
        paragraph.textContent = text;
        translation.appendChild(paragraph);
      });
    } else {
      const paragraph = document.createElement('p');
      paragraph.className = 'fh-source-note';
      paragraph.textContent = 'Translation not present in the source record.';
      translation.appendChild(paragraph);
    }

    if (chapterOneVerse) {
      const scriptPair = document.createElement('div');
      scriptPair.className = 'fh-scripture-pair';
      scriptPair.append(original, transliteration);
      blockquote.append(scriptPair, translation);
    } else {
      blockquote.append(original, transliteration, translation);
    }
    figure.appendChild(blockquote);
    if (!chapterOneVerse) {
      const caption = document.createElement('figcaption');
      caption.append('— ');
      const citation = document.createElement('cite');
      citation.textContent = 'Śrīmad Bhāgavatam ' + canto + '.' + chapter + '.' + range;
      caption.appendChild(citation);
      figure.appendChild(caption);
    }
    wrapper.appendChild(figure);

    const sridharaSanskrit = sridharaForRange(sridharaEntries, entry.start, entry.end, chapter);
    const commentaryStatus = commentaryStatusForRange(localCommentaryEntries, entry.start, entry.end);
    const commentaryText = commentaryForRange(commentaryEntries, entry.start, entry.end) ||
      commentaryForRange(localCommentaryEntries, entry.start, entry.end);
    const commentaryNote = commentaryStatus === 'no-commentary'
      ? 'The pinned Śrīdhara source marks this verse as having no separate commentary.'
      : commentaryStatus === 'source-gap'
        ? 'The pinned Śrīdhara source has a gap here.'
        : sridharaSanskrit
          ? 'The English translation of Śrīdhara Bhāṣya is not available for this passage yet.'
          : 'No Śrīdhara source block is available for this passage yet.';

    const bhasya = document.createElement('section');
    bhasya.className = 'fh-bhasya';
    bhasya.setAttribute('aria-label', 'Śrīdhara Bhāṣya');
    const bhasyaLabel = document.createElement('p');
    bhasyaLabel.className = 'fh-section-label';
    bhasyaLabel.textContent = 'Śrīdhara Bhāṣya';
    const bhasyaText = document.createElement('p');
    bhasyaText.className = commentaryText ? 'fh-bhasya-text' : 'fh-source-note';
    bhasyaText.textContent = commentaryText || commentaryNote;
    bhasya.append(bhasyaLabel, bhasyaText);
    wrapper.appendChild(bhasya);

    const controls = document.createElement('div');
    controls.className = 'fh-controls';
    const wordSections = [];
    if (entry.synonyms) {
      const synonyms = document.createElement('p');
      synonyms.className = 'fh-wfw-list';
      appendSynonyms(synonyms, entry.synonyms);
      wordSections.push(makeDualSection('Bhāgavatam', 'gita-dual-gita', synonyms));
    } else {
      wordSections.push(makeDualSection('Bhāgavatam', 'gita-dual-gita', makeEmptyParagraph('No source text')));
    }
    const sridharaPairs = wordForWordForRange(wordForWordEntries, entry.start, entry.end);
    const sridharaWordNote = sridharaPairs.length
      ? makeWordForWordParagraph(sridharaPairs)
      : makeEmptyParagraph(
        sridharaSanskrit
          ? 'No Śrīdhara word-for-word glosses are entered for this commentary block yet.'
          : commentaryStatus === 'no-commentary'
            ? 'The pinned source marks this verse as having no separate Śrīdhara commentary.'
            : commentaryStatus === 'source-gap'
              ? 'The pinned Śrīdhara source has a gap for this verse.'
              : 'No Śrīdhara word-for-word source record is available for this verse.'
      );
    wordSections.push(makeDualSection('Śrīdhara', 'gita-dual-sridhara', sridharaWordNote));
    controls.appendChild(makeDetails('Word for Word', wordSections));

    const sridharaScript = document.createElement('div');
    sridharaScript.className = 'fh-scripture-source';
    if (sridharaSanskrit) {
      sridharaScript.append(
        makeParagraph(sridharaSanskrit, { lang: 'sa-Deva' }),
        makeParagraph(devanagariToIast(sridharaSanskrit), {
          italic: true,
          lang: 'sa-Latn',
          className: 'q-translit'
        })
      );
    } else {
      sridharaScript.appendChild(makeParagraph(
        commentaryStatus === 'source-gap' ? 'Source gap.' :
          commentaryStatus === 'no-commentary' ? 'No commentary.' :
            'Śrīdhara source record unavailable.',
        { className: 'fh-source-note' }
      ));
    }
    controls.appendChild(makeDetails('Śrīdhara Sanskrit', [sridharaScript]));
    wrapper.appendChild(controls);
    return wrapper;
  }

  function chapterTitleMap(config) {
    const titles = Object.assign({}, config.chapter_titles || {});
    try {
      Object.assign(titles, JSON.parse(root.dataset.chapterTitles || '{}'));
    } catch (_error) {
      // Keep the manifest's titles if optional page metadata is malformed.
    }
    return titles;
  }

  function chapterAnchorId(chapter) {
    return 'ch-' + canto + '-' + chapter;
  }

  function chapterReaderUrl(chapter) {
    return '/advaita/articles/srimad-bhagavatam-canto-' + pad(canto) +
      '-chapter-' + pad(chapter) + '-sridhara-svami/';
  }

  function selectedChapter(config) {
    const routeChapter = Number(root.dataset.chapter || 0);
    if (routeChapter >= 1 && routeChapter <= config.chapter_count) return routeChapter;
    const hash = String(location.hash || '');
    const cantoHash = hash.match(new RegExp('^#ch-' + canto + '-(\\d{1,3})$', 'i'));
    const legacyHash = hash.match(/^#chapter-(\d{1,3})$/i);
    const requested = cantoHash ? Number(cantoHash[1]) :
      legacyHash ? Number(legacyHash[1]) : 1;
    return requested >= 1 && requested <= config.chapter_count ? requested : 1;
  }

  function renderCantoContents(config) {
    document.body?.classList.add('fh-bhagavatam-reader-page');
    const titles = chapterTitleMap(config);
    const selectedChapterPage = root.dataset.chapter ? Number(root.dataset.chapter) : null;
    if (selectedChapterPage) document.body?.classList.add('fh-bhagavatam-focused-chapter');
    if (canto === 1 && selectedChapterPage === 1) {
      document.body?.classList.add('fh-bhagavatam-firehymn-demo');
    }
    const toc = document.createElement('nav');
    toc.className = 'fh-toc';
    toc.setAttribute('aria-label', 'Contents');
    const tocTitle = document.createElement('p');
    tocTitle.className = 'fh-toc-title';
    tocTitle.textContent = 'Contents';
    const list = document.createElement('ul');
    const fragment = document.createDocumentFragment();

    for (let chapter = 1; chapter <= config.chapter_count; chapter += 1) {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = selectedChapterPage
        ? chapterReaderUrl(chapter)
        : '#' + chapterAnchorId(chapter);
      link.dataset.chapter = String(chapter);
      link.textContent = String(canto) + '.' + chapter;
      item.appendChild(link);
      list.appendChild(item);

      // Chapter routes render only their selected chapter. The Contents rail
      // still links to every sibling chapter through its dedicated route.
      if (selectedChapterPage && chapter !== selectedChapterPage) continue;

      const shell = document.createElement('section');
      shell.className = 'fh-chapter-shell';
      if (selectedChapterPage === chapter) shell.classList.add('fh-selected-chapter');
      shell.id = chapterAnchorId(chapter);
      shell.dataset.chapter = String(chapter);
      shell.setAttribute('aria-labelledby', shell.id + '-title');
      const heading = document.createElement('h2');
      heading.id = shell.id + '-title';
      heading.textContent = selectedChapterPage === chapter
        ? 'Canto ' + canto + ', Chapter ' + chapter
        : String(canto) + '.' + chapter +
          (titles[String(chapter)] ? ' ' + titles[String(chapter)] : '');
      const placeholder = document.createElement('div');
      placeholder.className = 'fh-chapter-placeholder';
      placeholder.setAttribute('aria-hidden', 'true');
      shell.append(heading, placeholder);
      chapterShells.set(chapter, shell);
      chapterLoadStates.set(chapter, 'idle');
      fragment.appendChild(shell);
    }

    toc.append(tocTitle, list);
    host.replaceChildren(fragment);
    root.insertBefore(toc, host);
    root.classList.add('fh-firehymn-reader');
    if (heroTitle && !selectedChapterPage) {
      heroTitle.textContent = 'Canto ' + canto;
      const hero = heroTitle.closest('.gita-hero');
      hero?.querySelectorAll('.eyebrow, .subtitle, [data-bhagavatam-chapter-title]')
        .forEach((node) => node.remove());
    } else if (selectedChapterPage) {
      heroTitle?.closest('.gita-hero')?.remove();
    }
    titleNode?.remove();

    toc.addEventListener('click', (event) => {
      const link = event.target.closest('a[data-chapter]');
      if (!link || !link.getAttribute('href')?.startsWith('#')) return;
      const chapter = Number(link.dataset.chapter);
      const shell = chapterShells.get(chapter);
      if (shell) scheduleChapterLoad(chapter);
    });

    initFirehymnToc(toc);
    if ('IntersectionObserver' in window) {
      chapterObserver = new IntersectionObserver(() => scheduleChapterPump(), {
        rootMargin: '350px 0px',
        threshold: 0
      });
      chapterShells.forEach((shell) => chapterObserver.observe(shell));
    } else {
      chapterShells.forEach((shell, chapter) => {
        if (chapter <= 2) scheduleChapterLoad(chapter);
      });
    }
  }

  function initFirehymnToc(toc) {
    const main = document.querySelector('main');
    if (!toc || !main || !window.requestAnimationFrame) return;
    if (document.querySelector('.fh-toc-float')) return;
    const float = toc.cloneNode(true);
    float.className = 'fh-toc fh-toc-float';
    float.setAttribute('aria-label', 'Contents (follows the page)');
    document.body.appendChild(float);
    const links = float.querySelectorAll('a[data-chapter]');
    const heads = [];
    for (let i = 0; i < links.length; i += 1) {
      const href = links[i].getAttribute('href');
      const id = href.startsWith('#') ? href.slice(1) : '';
      const chapter = Number(links[i].dataset.chapter);
      heads.push(chapterShells.get(chapter) || (id ? document.getElementById(id) : null));
    }
    const GAP = 24;
    const MIN = 160;
    const MAX = 280;
    const LINE = 90;
    let fits = false;
    let active = -1;
    let queued = false;

    function layout() {
      const room = main.getBoundingClientRect().left - GAP - 16;
      fits = room >= MIN;
      if (fits) {
        const width = Math.min(room, MAX);
        float.style.width = width + 'px';
        float.style.left = (main.getBoundingClientRect().left - GAP - width) + 'px';
      }
    }

    function update() {
      queued = false;
      let now = -1;
      for (let i = 0; i < heads.length; i += 1) {
        if (heads[i] && heads[i].getBoundingClientRect().top <= LINE) now = i;
      }
      const focusedChapter = document.body?.classList.contains('fh-bhagavatam-focused-chapter') ||
        document.body?.classList.contains('fh-bhagavatam-firehymn-demo');
      if (now < 0 && focusedChapter) {
        const selectedChapter = Number(root.dataset.chapter || 0);
        for (let i = 0; i < links.length; i += 1) {
          if (Number(links[i].dataset.chapter) === selectedChapter) {
            now = i;
            break;
          }
        }
      }
      const shown = fits && now >= 0 && (focusedChapter || toc.getBoundingClientRect().bottom < 0);
      float.classList.toggle('shown', shown);
      if (now === active) return;
      if (active >= 0) {
        links[active].classList.remove('active');
        links[active].removeAttribute('aria-current');
      }
      active = now;
      if (active < 0) return;
      const link = links[active];
      link.classList.add('active');
      link.setAttribute('aria-current', 'location');
      const top = link.offsetTop;
      const bottom = top + link.offsetHeight;
      if (top < float.scrollTop + 8) float.scrollTop = top - 8;
      else if (bottom > float.scrollTop + float.clientHeight - 8) {
        float.scrollTop = bottom - float.clientHeight + 8;
      }
    }

    const isFirehymnDemo = document.body?.classList.contains('fh-bhagavatam-firehymn-demo');
    const isSelectedChapter = isFirehymnDemo ||
      document.body?.classList.contains('fh-bhagavatam-focused-chapter');
    function syncSourceContents() {
      if (!isSelectedChapter) return;
      if (window.matchMedia('(min-width: 761px)').matches) {
        toc.style.setProperty('display', 'none', 'important');
        toc.setAttribute('aria-hidden', 'true');
      } else {
        toc.style.removeProperty('display');
        toc.removeAttribute('aria-hidden');
      }
    }
    function schedule() {
      if (!queued) {
        queued = true;
        window.requestAnimationFrame(update);
      }
    }
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', () => {
      layout();
      syncSourceContents();
      schedule();
    });
    layout();
    syncSourceContents();
    update();
  }

  function currentVisibleChapter() {
    let current = 0;
    chapterShells.forEach((shell, chapter) => {
      const heading = shell.querySelector('h2');
      if (heading && heading.getBoundingClientRect().top <= 90) current = chapter;
    });
    return current || 1;
  }

  function scheduleChapterPump() {
    if (chapterPumpFrame) return;
    chapterPumpFrame = window.requestAnimationFrame(() => {
      chapterPumpFrame = 0;
      pumpVisibleChapters();
    });
  }

  function pumpVisibleChapters() {
    const activeChapter = currentVisibleChapter();
    const maxAhead = activeChapter + 2;
    const nearBottom = window.innerHeight + 350;
    let activeLoads = Array.from(chapterLoadStates.values())
      .filter((state) => state === 'loading').length;
    if (activeLoads >= 2) return;

    for (let chapter = 1; chapter <= chapterShells.size; chapter += 1) {
      if (activeLoads >= 2 || chapter > maxAhead) break;
      if (chapterLoadStates.get(chapter) !== 'idle') continue;
      const shell = chapterShells.get(chapter);
      const rect = shell?.getBoundingClientRect();
      if (!rect || rect.top > nearBottom || rect.bottom < -160) continue;
      chapterLoadStates.set(chapter, 'loading');
      activeLoads += 1;
      loadChapter(readerManifest, readerConfig, chapter, shell)
        .finally(() => {
          chapterLoadStates.set(chapter, shell?.querySelector('.sb-load-error') ? 'error' : 'loaded');
          scheduleChapterPump();
        });
    }
  }

  function scheduleChapterLoad(chapter) {
    const shell = chapterShells.get(chapter);
    if (!shell) return;
    const state = chapterLoadStates.get(chapter);
    if (state === 'loading' || state === 'queued' || state === 'loaded' || state === 'error') return;
    chapterLoadStates.set(chapter, 'loading');
    loadChapter(readerManifest, readerConfig, chapter, shell)
      .finally(() => {
        chapterLoadStates.set(chapter, shell.querySelector('.sb-load-error') ? 'error' : 'loaded');
        scheduleChapterPump();
      });
  }

  function handleChapterScroll() {
    scheduleChapterPump();
  }

  function chapterEnglishPath(config, chapter) {
    return config.english_path_template
      .replace('{chapter2}', pad(chapter))
      .replace('{chapter}', String(chapter));
  }

  function chapterSridharaUrl(manifest, config, chapter) {
    if (config.sridhara_mode === 'local-cached') {
      const path = config.sridhara_path_template.replace('{chapter2}', pad(chapter));
      return path.charAt(0) === '/' ? path : '/advaita/' + path;
    }
    const relativePath = config.sridhara_paths[String(chapter)];
    if (!relativePath) return '';
    return rawUrl(relativePath, manifest.primary_sanskrit.path_root, manifest.primary_sanskrit.commit);
  }

  function chapterEnglishUrl(manifest, config, chapter) {
    const localPath = config.english_path_overrides && config.english_path_overrides[String(chapter)];
    if (localPath) return localPath.charAt(0) === '/' ? localPath : '/advaita/' + localPath;
    return rawUrl(
      chapterEnglishPath(config, chapter),
      manifest.english_source.mirror_path_root,
      manifest.english_source.mirror_commit
    );
  }

  function commentaryUrl(manifest) {
    const path = (manifest.english_commentary && manifest.english_commentary.path) ||
      'assets/data/bhagavatam-sridhara-english-checkpoints.json';
    const versionedPath = path + (path.includes('?') ? '&' : '?') + 'v=20261104-coverage-status-1';
    return versionedPath.charAt(0) === '/' ? versionedPath : '/advaita/' + versionedPath;
  }

  async function loadChapter(manifest, config, chapter, targetShell) {
    const shell = targetShell || document.createElement('section');
    const placeholder = shell.querySelector('.fh-chapter-placeholder');
    const loading = document.createElement('p');
    loading.className = 'gita-loading fh-loading';
    loading.textContent = 'Loading verses…';
    if (placeholder) {
      placeholder.replaceWith(loading);
    } else if (!targetShell) {
      shell.className = 'fh-chapter-shell';
      shell.id = chapterAnchorId(chapter);
      shell.dataset.chapter = String(chapter);
      const heading = document.createElement('h2');
      heading.id = shell.id + '-title';
      heading.textContent = String(canto) + '.' + chapter;
      shell.append(heading, loading);
      host.replaceChildren(shell);
    } else {
      shell.appendChild(loading);
    }

    if (!targetShell) {
      if (heroTitle) heroTitle.textContent = 'Canto ' + canto + ', Chapter ' + chapter;
      if (titleNode) titleNode.textContent = 'Chapter ' + chapter;
    }
    setStatus('Loading Canto ' + canto + ', Chapter ' + chapter + '…');

    try {
      const englishUrl = chapterEnglishUrl(manifest, config, chapter);
      const sridharaUrl = chapterSridharaUrl(manifest, config, chapter);
      const commentaryUrlValue = commentaryUrl(manifest);
      const checkpointUrl = '/advaita/assets/data/bhagavatam-sridhara-checkpoints.json?v=20261015-canto2-source-alignment-1';
      const requests = [fetchText(englishUrl)];
      if (sridharaUrl) {
        requests.push(config.sridhara_mode === 'local-cached' ? fetchJson(sridharaUrl) : fetchText(sridharaUrl));
      }
      if (commentaryUrlValue) requests.push(fetchJson(commentaryUrlValue));
      requests.push(fetchJson(checkpointUrl));
      const results = await Promise.all(requests);
      const english = parseEnglish(results[0]);
      const overlayPath = config.english_path_overlays && config.english_path_overlays[String(chapter)];
      if (overlayPath) {
        const overlayUrl = overlayPath.charAt(0) === '/' ? overlayPath : '/advaita/' + overlayPath;
        const overlay = parseEnglish(await fetchText(overlayUrl));
        if (!overlay.entries.length) throw new Error('No verse records found in the local English overlay.');
        english.entries = english.entries
          .filter((entry) => !overlay.entries.some((replacement) =>
            replacement.end >= entry.start && replacement.start <= entry.end))
          .concat(overlay.entries)
          .sort((a, b) => a.start - b.start || a.end - b.end);
      }
      if (canto === 1) english.entries = alignCanto1EnglishEntries(english.entries, chapter);
      if (canto === 2) english.entries = alignCanto2EnglishEntries(english.entries, chapter);
      const sridharaResult = sridharaUrl ? results[1] : null;
      const commentaryResult = commentaryUrlValue ? results[sridharaUrl ? 2 : 1] : null;
      const checkpointResult = results[sridharaUrl ? (commentaryUrlValue ? 3 : 2) : (commentaryUrlValue ? 2 : 1)];
      const checkpoint = (checkpointResult && Array.isArray(checkpointResult.checkpoints))
        ? checkpointResult.checkpoints.find((item) =>
          item.id === 'canto-' + canto + '-chapter-' + chapter + '-release')
        : null;
      const wfwPaths = checkpoint && Array.isArray(checkpoint.reader_data_files)
        ? checkpoint.reader_data_files
        : [];
      const wfwResults = await Promise.all(wfwPaths.map((path) =>
        fetchJson(path.charAt(0) === '/' ? path : '/advaita/' + path)
      ));
      const wordForWordEntries = wfwResults.flatMap((data) => parseLocalWordForWord(data, canto, chapter));
      const localCommentaryEntries = wfwResults.flatMap((data) => parseLocalCommentary(data, canto, chapter));
      const sridharaEntries = sridharaUrl
        ? (config.sridhara_mode === 'local-cached'
          ? parseLocalSridhara(sridharaResult, canto, chapter)
          : parseSridhara(sridharaResult, canto, chapter))
        : [];
      const commentaryEntries = commentaryResult
        ? parseEnglishCommentary(commentaryResult, canto, chapter)
        : [];
      if (!english.entries.length) throw new Error('No verse records found in the English source file.');

      loading.remove();
      english.entries.forEach((entry) => {
        shell.appendChild(renderVerse(
          chapter,
          entry,
          sridharaEntries,
          commentaryEntries,
          wordForWordEntries,
          localCommentaryEntries
        ));
      });
      const annotated = english.entries.filter((entry) =>
        sridharaForRange(sridharaEntries, entry.start, entry.end, chapter)).length;
      const sourceMessage = annotated + ' of ' + english.entries.length + ' displayed verse records have Śrīdhara text.';
      setStatus('Canto ' + canto + ', Chapter ' + chapter + ' loaded · ' + sourceMessage);
      if (!targetShell) requestAnimationFrame(() => shell.scrollIntoView({ block: 'start' }));
      return true;
    } catch (error) {
      loading.replaceChildren(document.createTextNode('This chapter could not load: ' + error.message + ' '));
      const fallback = document.createElement('a');
      fallback.href = 'https://vedabase.io/en/library/sb/' + canto + '/' + chapter + '/advanced-view/';
      fallback.target = '_blank';
      fallback.rel = 'noopener noreferrer';
      fallback.textContent = 'Open this chapter in Vedabase.';
      loading.appendChild(fallback);
      loading.classList.add('sb-load-error');
      setStatus('Canto ' + canto + ', Chapter ' + chapter + ' could not be loaded.', true);
      return false;
    }
  }

  async function start() {
    try {
      const response = await fetch(root.dataset.manifest || '/advaita/assets/data/bhagavatam-sridhara-reader-manifest.json', { cache: 'force-cache' });
      if (!response.ok) throw new Error(response.status + ' ' + response.statusText);
      const manifest = await response.json();
      const config = manifest.cantos[String(canto)];
      if (!config) throw new Error('No canto configuration found.');
      readerManifest = manifest;
      readerConfig = config;

      renderCantoContents(config);
      window.addEventListener('scroll', handleChapterScroll, { passive: true });
      const selected = selectedChapter(config);
      const target = chapterShells.get(selected);
      if (root.dataset.chapter || location.hash) {
        requestAnimationFrame(() => target?.scrollIntoView({ block: 'start' }));
        scheduleChapterLoad(selected);
      } else {
        scheduleChapterLoad(1);
      }
      window.addEventListener('hashchange', () => {
        const chapter = selectedChapter(config);
        const shell = chapterShells.get(chapter);
        if (!shell) return;
        scheduleChapterLoad(chapter);
        scheduleChapterPump();
      });
      scheduleChapterPump();
    } catch (error) {
      setStatus('The reader could not start: ' + error.message, true);
    }
  }

  start();
})();
