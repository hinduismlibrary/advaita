(() => {
  const root = document.querySelector('[data-gita-chapter]');
  if (!root) return;

  // Keep reader disclosures responsive when page-level styles or click handlers interfere.
  root.addEventListener('click', (event) => {
    const target = event.target && event.target.nodeType === 1 ? event.target : event.target?.parentElement;
    const summary = target?.closest('.gita-controls > details.gita-details > summary');
    if (!summary || !root.contains(summary)) return;
    const details = summary.parentElement;
    if (!details || details.tagName !== 'DETAILS') return;
    event.preventDefault();
    details.open = !details.open;
    summary.setAttribute('aria-expanded', String(details.open));
  }, true);

  root.addEventListener('toggle', (event) => {
    const details = event.target;
    if (!details || details.tagName !== 'DETAILS' || !details.matches('.gita-controls > details.gita-details')) return;
    const summary = details.querySelector(':scope > summary');
    if (summary) summary.setAttribute('aria-expanded', String(details.open));
  }, true);

  const chapter = Number(root.dataset.gitaChapter);
  const counts = [47,72,43,42,29,47,30,28,34,42,55,20,35,27,20,24,28,78];
  const names = ["Arjuna Viṣāda Yoga","Sāṅkhya Yoga","Karma Yoga","Jñāna Karma Sannyāsa Yoga","Karma Sannyāsa Yoga","Ātma Saṃyama Yoga","Jñāna Vijñāna Yoga","Akṣara Brahma Yoga","Rāja Vidyā Rāja Guhya Yoga","Vibhūti Yoga","Viśvarūpa Darśana Yoga","Bhakti Yoga","Kṣetra Kṣetrajña Vibhāga Yoga","Guṇatraya Vibhāga Yoga","Puruṣottama Yoga","Daivāsura Sampad Vibhāga Yoga","Śraddhātraya Vibhāga Yoga","Mokṣa Sannyāsa Yoga"];
  const GITA_CHAPTER_DATA_URL = '/advaita/assets/data/bhagavad-gita-reader/chapter-' +
    String(chapter).padStart(2, '0') + '.json?v=20261225-gita-chapter-split-1';
  const VASUKI_MANIFEST_URL = '/advaita/assets/data/bhagavad-gita-vasuki-manifest.json?v=20260922-content-audit-1';

  const fetchJson = (url) => fetch(url).then((response) => {
    if (!response.ok) throw new Error('Could not load ' + url);
    return response.json();
  });

  const fetchText = (url) => fetch(url).then((response) => {
    if (!response.ok) throw new Error('Could not load ' + url);
    return response.text();
  });


  const sourceHeadingRe = /^##\s+([0-9०-९]+)[।.]\s*([0-9०-९]+)(?:\s*[-–—]\s*([0-9०-९]+))?/gmu;
  const sourceLabelRe = /^[ \t]*(श्रीधर|मधुसूदन|विश्वनाथ|बलदेव)(?:ः[ \t]*-[ \t]*|[ \t]+-[ \t]*|[ \t]+:[ \t]*)/gmu;
  const sourceVerseMarkerRe = /॥\s*([0-9०-९]+)(?:\s*[-–—]\s*([0-9०-९]+))?\s*(?:॥|।)/g;

  const devanagariNumber = (value) => [...String(value || '')].reduce((total, character) => {
    const digit = '०१२३४५६७८९'.indexOf(character);
    return total * 10 + (digit >= 0 ? digit : Number(character) || 0);
  }, 0);

  const rangeFromMarker = (marker) => ({
    start: devanagariNumber(marker[1]),
    end: marker[2] ? devanagariNumber(marker[2]) : devanagariNumber(marker[1])
  });

  const lastSourceVerseRange = (value) => {
    const markers = Array.from(String(value || '').matchAll(sourceVerseMarkerRe));
    return markers.length ? rangeFromMarker(markers[markers.length - 1]) : null;
  };

  const pickVasukiByVerse = (markdown, manifest, chapterNumber) => {
    const text = String(markdown || '').replace(/\r\n?/g, '\n');
    const headings = Array.from(text.matchAll(sourceHeadingRe))
      .filter((heading) => devanagariNumber(heading[1]) === chapterNumber);
    if (!headings.length) {
      throw new Error('No Vasuki verse headings found for chapter ' + chapterNumber);
    }

    const groups = new Map();
    headings.forEach((heading, headingIndex) => {
      const blockStart = heading.index;
      const blockEnd = headingIndex + 1 < headings.length ? headings[headingIndex + 1].index : text.length;
      const block = text.slice(blockStart, blockEnd);
      const labels = Array.from(block.matchAll(sourceLabelRe));
      if (!labels.length) return;

      const firstLabel = labels[0];
      const prelude = block.slice(heading[0].length, firstLabel.index);
      const preludeRanges = Array.from(prelude.matchAll(sourceVerseMarkerRe)).map(rangeFromMarker);
      const fallbackRange = {
        start: devanagariNumber(heading[2]),
        end: heading[3] ? devanagariNumber(heading[3]) : devanagariNumber(heading[2])
      };

      labels.filter((label) => label[1] === 'श्रीधर').forEach((label) => {
        const beforeLabel = block.slice(0, label.index);
        const range = label.index === firstLabel.index && preludeRanges.length
          ? {
              start: Math.min(...preludeRanges.map((item) => item.start)),
              end: Math.max(...preludeRanges.map((item) => item.end))
            }
          : (lastSourceVerseRange(beforeLabel) || fallbackRange);
        const labelIndex = labels.indexOf(label);
        const bodyStart = label.index + label[0].length;
        const bodyEnd = labelIndex + 1 < labels.length ? labels[labelIndex + 1].index : block.length;
        const body = block.slice(bodyStart, bodyEnd).trim();
        if (!body) return;

        const key = range.start + '-' + range.end;
        const group = groups.get(key) || {start: range.start, end: range.end, sections: []};
        group.sections.push(body);
        groups.set(key, group);
      });
    });

    const result = {};
    groups.forEach((group) => {
      const commentary = group.sections.join('\n\n');
      for (let verse = group.start; verse <= group.end; verse += 1) {
        result[verse] = {sc: commentary, start: group.start, end: group.end};
      }
    });
    return result;
  };

  const esc = (value) => String(value || '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const lines = (value) => esc(value).replace(/\n/g, '<br>');

  const capitalizeEnglishStart = (value) => String(value || '').replace(/^(\s*[““‘"'(\[]*\s*)([a-z])/u, (_, prefix, first) => prefix + first.toUpperCase());

  const simplifyCommentaryVoice = (value) => {
  let text = String(value ?? '');
  const edits = [
    [/^Then what follows\?\s*He says,\s*“insufficient.”\s*/u, ''],
    [/^Therefore he says how you should act, in “at the approaches.” Remaining at your own assigned places of battle at the approaches—the entrances into the formation—without abandoning them, all of you should protect Bhīṣma on every side,/u,
      'At the approaches means the entrances into the formation. Remain at your assigned battle positions without abandoning them. All of you should protect Bhīṣma on every side,'],
    [/^Having heard Duryodhana’s words filled with such respect, what did Bhīṣma do\? He says in “of him.” Producing joy in that king, the grandsire Bhīṣma roared loudly like a lion and blew his conch\./u,
      'Having heard Duryodhana’s respectful words, Bhīṣma roared like a lion, bringing joy to the king, and blew his conch.'],
    [/^Then, in the five verses beginning “then,” he describes the battle enthusiasm that arose in the Pāṇḍava army\./u,
      'The five verses beginning with then describe the enthusiasm for battle that arose in the Pāṇḍava army.'],
    [/^He shows this very thing in detail in “Pāñcajanya.”\s*/u, 'The verse explains this in detail. '],
    [/^On “until I see these”: One may object, “You are a fighter, not a spectator of the battle.” To this he says: “With whom am I to fight\?”/u,
      'On the words until I see these. Though Arjuna is a fighter rather than a spectator, he asks. With whom am I to fight?'],
    [/^What happened next\? Sañjaya says, “Thus.” Guḍākā means sleep; Arjuna is its lord, one who has conquered sleep\. Thus addressed by Arjuna, Hṛṣīkeśa placed the best of chariots between the two armies, O Bhārata—O Dhṛtarāṣṭra\./u,
      'Thus addressed by Arjuna, Hṛṣīkeśa placed the best of chariots between the two armies, O Bhārata, meaning O Dhṛtarāṣṭra. Guḍākā means sleep, and Arjuna is its lord because he has conquered sleep.'],
    [/^What happened then\?\s*He says:\s*/u, ''],
    [/^Then what did he do\?\s*He says,\s*“those.”\s*/u, ''],
    [/^If it is asked, “Do you not see victory and the other results?” he answers, “I do not desire them.” He expands this in the verse and a half beginning “What use is kingdom to us?”\s*/u,
      'Arjuna does not desire victory or its other results. The following verse and a half expands this point. '],
    [/^Suppose it is said: “If, out of compassion, you do not kill them, they will certainly kill you out of greed for the kingdom. Therefore kill them and enjoy the kingdom.” He answers in the verse and a half beginning “these I do not wish to kill.”\s*/u,
      ''],
    [/\bOne may object:/gu, 'An objection is raised:'],
    [/To this he replies in the verse and a half beginning “sin.”/gu, 'The reply begins in the verse and a half beginning sin.'],
    [/therefore he says, “one’s own people indeed.”/gu, 'therefore Arjuna speaks of his own people.'],
    [/He answers in the two verses beginning “although.”/gu, 'The answer is given in the two verses beginning although.'],
    [/^In this condition he says, “there will be social mixture and the like”:\s*/u, 'The words there will be social mixture and the like mean this: '],
    [/^Because they are resolved to kill their relatives, he says “alas” and the rest:\s*/u, 'Arjuna laments that they are resolved to kill their relatives: '],
    [/^Being afflicted and wishing for death, he says, “If they should kill me.” If they kill me while I sit quietly and unresisting, that killing would be most beneficial for me, since it would prevent sin from arising\./u,
      'Afflicted and wishing for death, Arjuna says that if they kill him while he sits quietly and does not resist, it would benefit him by preventing sin.'],
    [/^Then, expecting what happened, Sañjaya says, “having spoken thus”:\s*in the battle, on the seat above the chariot, he sat down; his mind was shaken and trembling with grief\./u,
      'After speaking thus, Arjuna sat on the chariot seat, his mind shaken and trembling with grief.'],
    [/^Then, expecting what happened, Sañjaya said “him thus”:\s*he whose eyes were full and agitated with tears;\s*to Arjuna grieving in the manner described, Madhusūdana spoke these words\./u,
      'Arjuna was grieving as described, with tears filling his eyes. Madhusūdana spoke these words to him.'],
    [/^He says that very speech: Śrī Bhagavān said, “from where?” From what cause has this impurity, this delusion, come upon you in this perilous crisis\?/u,
      'Śrī Bhagavān said. From what cause has this impurity, this delusion, come upon you in this perilous crisis?'],
    [/^If you say that he could not even maintain his body, he answers:/u,
      'If the objection is that he could not maintain his body without killing them, the reply is:'],
    [/He shows both:/u, 'The two possibilities are'],
    [/^If you say, “Consider and do what is proper,” he says:/u, 'Arjuna replies:'],
    [/^Expecting what Arjuna did after saying this, Sañjaya said: “Thus”—the meaning is clear\./u,
      'Sañjaya says thus. The meaning is clear.'],
    [/^Then, expecting what happened, he says: Hṛṣīkeśa said to him “as if laughing,” that is, with a cheerful face\./u,
      'Hṛṣīkeśa spoke to Arjuna with a cheerful face, as if smiling.'],
    [/He gives the reason why they are not to be grieved:/gu, 'They are not to be grieved for this reason:'],
    [/He answers:/gu, 'The answer is:'],
    [/he answers:/gu, 'the answer is:'],
    [/He gives the reason with “no one can destroy…”/gu, 'The reason appears in the words no one can destroy:'],
    [/He shows that the bodies have the nature of coming and going:/gu, 'These bodies come and go and have an end.'],
    [/He establishes this by the absence of the six modifications:/gu, 'The absence of the six modifications establishes this:'],
    [/He clarifies immortality by showing the absence of any means of killing:/gu, 'Immortality is clarified by showing that there is no means of killing:'],
    [/He gives the reasons:/gu, 'The reasons are:'],
    [/He concludes:/gu, 'The conclusion is:'],
    [/^Thus he said that there is no grief because the Self lacks birth and destruction\./u,
      'Thus there is no cause for grief because the Self is free from birth and destruction.'],
    [/He concludes the instruction on the difficult-to-understand Self and its freedom from lamentation:/gu,
      'This concludes the teaching on the difficult-to-understand Self and freedom from lamentation:'],
    [/He states the fault in the opposite case:/gu, 'The fault in the opposite case is:'],
    [/He concludes the teaching of knowledge-yoga and introduces karma-yoga, its means:/gu,
      'The teaching of knowledge-yoga ends here. Karma-yoga is introduced as its means:'],
    [/He explains the difference:/gu, 'The difference is:'],
    [/he prevents it:/gu, 'the reply is:'],
    [/He says:\s*do not become/gu, 'Do not become'],
    [/He explains how actions become a means of liberation:/gu, 'Actions become a means of liberation in this way:'],
    [/Therefore, while stating the signs of the perfected, he describes the inner means until the chapter’s end\. First he answers:/u,
      'The signs of the perfected person also reveal the inner disciplines through the end of the chapter. The first sign is:'],
    [/He establishes by contrast that sense-restraint is a means of sthitaprajña:/gu,
      'By contrast, sense-restraint is a means to steady wisdom:'],
    [/He gives the reason for the absence of intellect in the unyoked:/gu,
      'The reason for the absence of understanding in the unyoked is:'],
    [/He concludes that sense-restraint is both means and mark:/gu,
      'Sense-restraint is both the means and the mark:'],
    [/He praises and concludes the knowledge-nistha taught:/gu,
      'This closes the teaching on steadfastness in knowledge:'],
    [/the compassionate Lord cannot truly be a deluder; he says it only appears so through his own error\./u,
      'the compassionate Lord does not delude him. Arjuna recognizes that the confusion comes from his own error.'],
    [/Having taught karma-yoga for the purification of the ignorant person’s inner organ, He explains that action is unnecessary for the knower:/u,
      'For the knower, action is unnecessary:'],
    [/He shows how desire is an enemy:/u, 'Desire is an enemy:'],
    [/He praises the knowledge-sacrifice by explaining several sacrifices according to the qualifications of practitioners\./u,
      'The knowledge-sacrifice is praised through examples of sacrifices suited to different practitioners.']
  ];
  for (const [pattern, replacement] of edits) text = text.replace(pattern, replacement);

  text = text.replace(/^If it is asked, “Do you not see victory and the other results\?” he answers, “I do not desire them\.” He expands this in the verse and a half beginning “What use is kingdom to us\?”\s*/u, 'Arjuna does not desire victory or its other results. The following verse and a half expands this point. ');
  text = text.replace(/^He says that very speech: Śrī Bhagavān said, “from where\?” From what cause has this impurity, this delusion, come upon you in this perilous crisis\?/u, 'Śrī Bhagavān said. From what cause has this impurity, this delusion, come upon you in this perilous crisis?');
  text = text.replace(/The compassionate Lord cannot truly be a deluder; he says it only appears so through his own error\./u, 'The compassionate Lord does not delude him. Arjuna recognizes that the confusion comes from his own error.');
  text = text.replace(/^The disciplines that are means for the seeker are themselves the natural marks of the perfected one\. Therefore, while stating the signs of the perfected, he describes the inner means until the chapter’s end\. First the answer is:/u, 'The disciplines that guide the seeker are also marks of the perfected one. The signs of perfection reveal the inner practice through the end of the chapter. The first sign is:');
  return text;
};

  const normalizeEnglishSentences = (value) => {
    let text = simplifyCommentaryVoice(value || '')
      .replace(/\r\n?/g, '\n')
      .replace(/[ \t]+/g, ' ')
      .replace(/“([^”]*)”/g, '$1')
      .replace(/‘([^’]*)’/g, '$1')
      .replace(/["“”]/g, '')
      .replace(/[‘’]/g, "'")
      .replace(/(^|[\s(\[{])'([^'\n]+)'(?=$|[\s.,!?;:)\]}])/g, '$1$2')
      .replace(/(\d)\s*[–—]\s*(\d)/g, '$1-$2')
      .replace(/\s*[—–]\s*/g, ', ')
      .replace(/\s*;\s*/g, '. ')
      .replace(/\s*:\s*/g, '. ')
      .replace(/[()[\]]/g, '')
      .replace(/[ \t]*([,.!?])/g, '$1')
      .replace(/([,.!?])(?=[A-Za-z])/g, '$1 ')
      .replace(/\.{2,}/g, '.')
      .replace(/\n{3,}/g, '\n\n')
      .replace(/[ \t]{2,}/g, ' ')
      .trim();
    text = text.replace(/(^|[.!?]\s+|\n+)([a-z])/gu, (_, boundary, first) => boundary + first.toUpperCase());
    if (text && !/[.!?]$/u.test(text)) text += '.';
    return text;
  };

  const devanagariToIast = (value) => {
    const independent = {'अ':'a','आ':'ā','इ':'i','ई':'ī','उ':'u','ऊ':'ū','ऋ':'ṛ','ॠ':'ṝ','ऌ':'ḷ','ॡ':'ḹ','ए':'e','ऐ':'ai','ओ':'o','औ':'au','ॐ':'oṃ'};
    const consonants = {'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ṅ','च':'c','छ':'ch','ज':'j','झ':'jh','ञ':'ñ','ट':'ṭ','ठ':'ṭh','ड':'ḍ','ढ':'ḍh','ण':'ṇ','त':'t','थ':'th','द':'d','ध':'dh','न':'n','प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'v','श':'ś','ष':'ṣ','स':'s','ह':'h','ळ':'ḷ'};
    const matras = {'ा':'ā','ि':'i','ी':'ī','ु':'u','ू':'ū','ृ':'ṛ','ॄ':'ṝ','ॢ':'ḷ','ॣ':'ḹ','े':'e','ै':'ai','ो':'o','ौ':'au'};
    const marks = {'ं':'ṃ','ः':'ḥ','ँ':'m̐','ऽ':'’','।':' |','॥':' ||','०':'0','१':'1','२':'2','३':'3','४':'4','५':'5','६':'6','७':'7','८':'8','९':'9'};
    const s = String(value || '');
    let out = '';
    for (let i = 0; i < s.length; i += 1) {
      const ch = s[i];
      if (independent[ch]) { out += independent[ch]; continue; }
      if (consonants[ch]) {
        out += consonants[ch];
        const next = s[i + 1];
        if (next === '्') { i += 1; continue; }
        if (matras[next]) { out += matras[next]; i += 1; continue; }
        out += 'a';
        continue;
      }
      if (matras[ch]) { out += matras[ch]; continue; }
      if (ch === '्' || ch === '़') continue;
      out += marks[ch] ?? ch;
    }
    return out.replace(/\s+([|])/g, ' $1').replace(/\s{2,}/g, ' ').trim();
  };

  const iastToDevanagari = (value) => {
    const vowels = {'a':'अ','ā':'आ','i':'इ','ī':'ई','u':'उ','ū':'ऊ','ṛ':'ऋ','ṝ':'ॠ','ḷ':'ऌ','ḹ':'ॡ','e':'ए','ai':'ऐ','o':'ओ','au':'औ'};
    const consonants = {'kh':'ख','gh':'घ','ṅ':'ङ','ch':'छ','jh':'झ','ñ':'ञ','ṭh':'ठ','ṭ':'ट','ḍh':'ढ','ḍ':'ड','ṇ':'ण','th':'थ','dh':'ध','ph':'फ','bh':'भ','ś':'श','ṣ':'ष','k':'क','g':'ग','c':'च','j':'ज','t':'त','d':'द','n':'न','p':'प','b':'ब','m':'म','y':'य','r':'र','l':'ल','v':'व','s':'स','h':'ह'};
    const vowelMarks = {'a':'','ā':'ा','i':'ि','ī':'ी','u':'ु','ū':'ू','ṛ':'ृ','ṝ':'ॄ','ḷ':'ॢ','ḹ':'ॣ','e':'े','ai':'ै','o':'ो','au':'ौ'};
    const marks = {'ṃ':'ं','ḥ':'ः','m̐':'ँ','’':'ऽ'};
    const convertWord = (word) => {
      let out = '';
      let i = 0;
      let afterConsonant = false;
      while (i < word.length) {
        const two = word.slice(i, i + 2);
        const one = word[i];
        if (marks[two]) { out += marks[two]; i += 2; continue; }
        if (marks[one]) { out += marks[one]; i += 1; continue; }
        const consonant = consonants[two] ? two : (consonants[one] ? one : '');
        if (consonant) {
          if (afterConsonant) out += '्';
          out += consonants[consonant];
          i += consonant.length;
          afterConsonant = true;
          if (word.slice(i, i + 1) === '̇') i += 1;
          continue;
        }
        const vowel = vowels[two] ? two : (vowels[one] ? one : '');
        if (vowel) {
          if (afterConsonant) out += vowelMarks[vowel];
          else out += vowels[vowel];
          i += vowel.length;
          afterConsonant = false;
          continue;
        }
        if (one === '्') { out += '्'; i += 1; afterConsonant = false; continue; }
        out += one;
        i += 1;
        afterConsonant = false;
      }
      return out;
    };
    return String(value || '').split(/(\s+|[-–—/|.,;:!?()[\]“”‘’'"])/u).map((part) => {
      if (!part || /^\s+$/.test(part) || /^[\-–—/|.,;:!?()[\]“”‘’'"]$/u.test(part)) return part;
      return convertWord(part);
    }).join('');
  };

  const parseWordMeaning = (value) => String(value || '')
    .replace(/<br\s*\/?>(?=.)/gi, '\n')
    .split(/[;\n]+/)
    .map((entry) => entry.trim())
    .filter(Boolean)
    .map((entry) => {
      const separator = entry.match(/\s*[—–]\s*|\s+-\s+/u);
      if (!separator) return [entry, ''];
      const index = separator.index;
      return [entry.slice(0, index).trim(), entry.slice(index + separator[0].length).trim()];
    })
    .filter((pair) => pair[0]);

  const cleanVisibleGloss = (value) => String(value || '')
    .replace(/“([^”]*)”/g, '$1')
    .replace(/‘([^’]*)’/g, '$1')
    .replace(/["“”]/g, '')
    .replace(/[‘’]/g, "'")
    .replace(/(^|[\s(\[{])'([^'\n]+)'(?=$|[\s.,!?;:)\]}])/g, '$1$2')
    .replace(/\s*[—–]\s*/g, ' ')
    .replace(/[;:]/g, '')
    .replace(/[()[\]]/g, '')
    .replace(/\s+/g, ' ')
    .trim();

  const renderWordMeaningRows = (value, emptyText) => {
    const pairs = parseWordMeaning(value);
    if (!pairs.length) return '<p class="gita-dual-empty">' + esc(emptyText || 'Word-for-word meaning unavailable in the pinned source record.') + '</p>';
    return '<div class="gita-word-list">' + pairs.map((pair) => {
      const term = pair[0];
      const devanagari = /[\u0900-\u097F]/u.test(term) ? term : iastToDevanagari(term);
      const iast = /[\u0900-\u097F]/u.test(term) ? devanagariToIast(term) : term;
      const gloss = capitalizeEnglishStart(cleanVisibleGloss(pair[1]));
      return '<div class="gita-word-row"><span class="gita-word-dev" lang="sa-Deva">' + esc(devanagari) + '</span> <span class="gita-word-iast"><em>' + esc(iast) + '</em></span> <span class="gita-word-gloss">' + esc(gloss) + '</span></div>';
    }).join('') + '</div>';
  };

  const VEDICSCRIPTURES_GITA_COMMIT = '43dfc8db815d01e15a347ea294b089334cf2aa17';
  const VEDICSCRIPTURES_GITA_BASE = 'https://raw.githubusercontent.com/vedicscriptures/bhagavad-gita/' + VEDICSCRIPTURES_GITA_COMMIT + '/slok/';
  const VEDICSCRIPTURES_COUNTS = [47,72,43,42,29,47,30,28,34,42,55,20,35,27,20,24,28,78];
  const verseUrl = (n) => VEDICSCRIPTURES_GITA_BASE + 'bhagavadgita_chapter_' + chapter + '_slok_' + n + '.json';
  const cleanApiTransliteration = (value) =>
    String(value || '')
      .replace(/\s*(?:\|\||।।)\s*[0-9०-९]+(?:[-–][0-9०-९]+)?\s*(?:\|\||।।)\s*$/g, '')
      .replace(/\s*\.\s*/g, '\n')
      .trim();

  const cleanApiTranslation = (value) =>
    String(value || '')
      .replace(/^\s*[0-9०-९]+\.[0-9०-९]+\.?\s*/, '')
      .replace(/\s+/g, ' ')
      .replace(/\s+([,.;!?])/g, '$1')
      .replace(/,\s*,/g, ',')
      .trim();

  const expandEntries = (entries) => {
    const out = {};
    (entries || []).filter(Boolean).forEach((entry) => {
      const nums = String(entry.verse_number || '').match(/\d+/g);
      if (!nums || !nums.length) return;
      const first = Number(nums[0]);
      const last = Number(nums[nums.length - 1]);
      for (let n = first; n <= last; n += 1) out[n] = entry;
    });
    return out;
  };

  const getSourceRange = (entry, fallback) => {
    const nums = String(entry && entry.verse_number || fallback).match(/\d+/g) || [String(fallback)];
    const start = Number(nums[0]) || fallback;
    const end = Number(nums[nums.length - 1]) || start;
    return {start, end};
  };

  const groupedWordMeaningSlices = {
    '1:29-31': [[0, 1], [2], [3]],
    '2:42-43': [[0], [1, 2]],
    '4:29-30': [[0], [1, 2]],
    '5:8-9': [[0], [1, 2]],
    '5:27-28': [[0], [1, 2]],
    '11:26-27': [[0], [1, 2]],
    '12:3-4': [[0], [1, 2]],
    '16:13-15': [[0], [1], [2]]
  };

  const pickWordMeaning = (entry, n) => {
    const value = String(entry && entry.word_meanings || '').trim();
    if (!value) return '';
    const range = getSourceRange(entry, n);
    if (range.start === range.end) return value;
    const parts = value.split(/\n+/).map((part) => part.trim()).filter(Boolean);
    const span = range.end - range.start + 1;
    const sliceMap = groupedWordMeaningSlices[chapter + ':' + range.start + '-' + range.end];
    if (sliceMap) {
      const selected = sliceMap[n - range.start] || [];
      return selected.map((index) => parts[index]).filter(Boolean).join('\n');
    }
    if (parts.length === span) return parts[n - range.start] || '';
    return n === range.start ? value : '';
  };

  const pickSanskritVerse = (entry, n) => {
    const value = String(entry && entry.sanskrit_text || '');
    const re = new RegExp('(?:\\|\\||।।)\\s*' + chapter + '\\.(\\d+)\\s*(?:\\|\\||।।)', 'g');
    const matches = Array.from(value.matchAll(re));
    const index = matches.findIndex((match) => Number(match[1]) === n);
    if (index < 0) return value;
    const start = index === 0 ? 0 : matches[index - 1].index + matches[index - 1][0].length;
    const end = matches[index].index + matches[index][0].length;
    return value.slice(start, end).trim();
  };

  const pickCommentaryVerse = (entry, n) => {
    const value = String(entry && entry.commentary || '');
    const re = new RegExp('(?:\\|\\||।।)\\s*' + chapter + '\\.(\\d+)\\s*(?:\\|\\||।।)', 'g');
    const matches = Array.from(value.matchAll(re));
    const index = matches.findIndex((match) => Number(match[1]) === n);
    if (index < 0) return value;
    const start = matches[index].index;
    const end = index + 1 < matches.length ? matches[index + 1].index : value.length;
    return value.slice(start, end).trim();
  };

  const makeVerse = (d, meanings, sourceMode) => {
    const n = d.verse;
    const rootText = sourceMode === 'legacy'
      ? String(d.slok || '').replace(/\|\|[^|]+\|\|/g, '').replace(/\|/g, '').replace(/\\n/g, '\n').replace(/\s+\d+-\d+\s*$/, '')
      : String(d.slok || '').replace(/(?:\|\||।।)\s*[0-9०-९]+(?:[-–][0-9०-९]+)?\s*(?:\|\||।।)/g, '').replace(/\|/g, '');
    const rootLines = rootText.split('\n').map((x) => x.trim()).filter(Boolean).join('<br>');
    const englishSource = sourceMode === 'legacy'
      ? (d.gambir && d.gambir.et ? d.gambir.et : 'English translation unavailable in the source record.')
      : (d.mukEnglish || d.apiEnglish || 'English translation unavailable in the pinned source records.');
    const english = lines(normalizeEnglishSentences(englishSource));
    const key = chapter + '.' + n;
    const wordMeaning = sourceMode === 'legacy'
      ? lines(meanings[key] || 'Word-for-word meaning unavailable in the source record.')
      : lines(d.wordMeaning || 'Word-for-word meaning unavailable in the pinned source record.');
    const transliteration = sourceMode === 'legacy'
      ? lines(d.transliteration || 'Transliteration unavailable in the source record.')
      : d.transliteration
        ? lines(d.transliteration)
        : '';
    const sridhara = sourceMode === 'legacy'
      ? (d.srid && d.srid.sc ? {sc: d.srid.sc, start: n, end: n} : null)
      : (d.srid && d.srid.start === n ? d.srid : null);
    const commentary = sridhara
      ? lines(sridhara.sc)
      : '';
    const translatedCommentary = sridhara
      ? lines(normalizeEnglishSentences(d.translatedCommentary || (sourceMode === 'legacy' && d.srid && d.srid.et ? d.srid.et : 'Śrīdhara commentary is loading.')))
      : '';

    const translationRange = d.mukTranslationRange || {start: n, end: n};
    const hasGroupedTranslation = sourceMode === 'mukundananda' &&
      Number(translationRange.start) !== Number(translationRange.end);
    const groupedTranslationContinuation = hasGroupedTranslation && n !== Number(translationRange.start);
    const rangeLabel = 'BG ' + chapter + '.' + translationRange.start + '–' + chapter + '.' + translationRange.end;
    const translationPanel = groupedTranslationContinuation
      ? '<p class="gita-translation">The translation for ' + rangeLabel + ' is shown with verse ' +
        translationRange.start + '. <a href="#gita-' + chapter + '-' + translationRange.start + '">View it there</a>.</p>'
      : '<p class="gita-translation">' + (hasGroupedTranslation
        ? '<span class="gita-translation-range">' + rangeLabel + '</span><br>'
        : '') + english + '</p>';
    const verseId = 'gita-' + chapter + '-' + n;
    const wordMeaningPanelId = verseId + '-word-for-word-panel';
    const sridharaPanelId = verseId + '-sridhara-sanskrit-panel';
    const wordMeaningPanel = '<details class="gita-details gita-word-for-word"><summary aria-controls="' + wordMeaningPanelId + '" aria-expanded="false">Word for Word</summary><div class="gita-reveal" id="' + wordMeaningPanelId + '">' +
      renderWordMeaningRows(wordMeaning, 'No word-for-word meaning is supplied separately in the pinned source record.') +
      '</div></details>';
    const hasTransliteration = !!transliteration && !/unavailable in the source/i.test(transliteration);
    const transliterationMarkup = '<p class="gita-transliteration" lang="sa-Latn"><em>' +
      (hasTransliteration ? transliteration : (rootText ? lines(devanagariToIast(rootText)) : '')) +
      '</em></p>';

    const commentaryPanel = sridhara
      ? '<section class="gita-commentary" aria-label="Śrīdhara commentary"><h3>Śrīdhara</h3><p class="gita-commentary-text">' + translatedCommentary + '</p></section>'
      : '';

    return '<article class="gita-verse" id="' + verseId + '">' +
      '<h2><span>BG</span> ' + chapter + '.' + n + '</h2><hr class="gita-verse-rule">' +
      '<div class="scripture-script-pair gita-script-pair"><div class="gita-sanskrit" lang="sa-Deva">' + rootLines + '</div>' +
      transliterationMarkup + '</div>' +
      translationPanel +
      commentaryPanel +
      '<div class="gita-controls">' +
      wordMeaningPanel +
      (sridhara ? '<details class="gita-details"><summary aria-controls="' + sridharaPanelId + '" aria-expanded="false">Śrīdhara Sanskrit' +
        (sridhara.start !== sridhara.end ? ' (' + chapter + '.' + sridhara.start + '–' + sridhara.end + ')' : '') +
        '</summary><div class="gita-reveal" id="' + sridharaPanelId + '"><div class="scripture-script-pair gita-script-pair"><p lang="sa-Deva">' + commentary + '</p><p class="gita-transliteration" lang="sa-Latn"><em>' + lines(devanagariToIast(sridhara.sc)) + '</em></p></div></div></details>' : '') +
      '</div>' +
      '</article>';
  };

  const renderChapter = (data, meanings, sourceMode) => {
    root.innerHTML = '<header class="gita-hero"><p class="eyebrow">Śrīmad Bhagavad Gītā</p><h1>' + chapter + '. ' + names[chapter - 1] + '</h1><div class="gita-rule" aria-hidden="true"></div></header>' +
      '<nav class="gita-chapter-nav" aria-label="Chapter navigation"><a class="gita-nav-all" href="/advaita/pages/bhagavad-gita/">All chapters</a>' + (chapter > 1 ? '<a class="gita-nav-prev" href="/advaita/articles/bhagavad-gita-chapter-' + (chapter - 1) + '/">← Previous</a>' : '') + (chapter < 18 ? '<a class="gita-nav-next" href="/advaita/articles/bhagavad-gita-chapter-' + (chapter + 1) + '/">Next chapter →</a>' : '') + '</nav>' +
      '<details class="gita-contents"><summary>Verse index</summary><ol>' + data.map((d) => '<li><a href="#gita-' + chapter + '-' + d.verse + '">Verse ' + d.verse + '</a></li>').join('') + '</ol></details>' +
      data.map((d) => makeVerse(d, meanings, sourceMode)).join('');
    window.VDInitDocsToc?.();
  };

  const load = async () => {
    root.innerHTML = '<p class="gita-loading">Loading chapter text…</p>';

    const vasukiManifest = await fetchJson(VASUKI_MANIFEST_URL);
    const vasukiChapter = (vasukiManifest.chapters || {})[String(chapter)] || {};
    const vasukiPath = vasukiManifest._meta.source_path + '/' + vasukiChapter.file;
    const vasukiUrl = 'https://raw.githubusercontent.com/vishvAsa/mahAbhAratam/' + vasukiManifest._meta.source_commit + '/' + vasukiPath;
    const [chapterSources, vasukiMarkdown] = await Promise.all([
      fetchJson(GITA_CHAPTER_DATA_URL),
      fetchText(vasukiUrl)
    ]);
    const common = chapterSources.common || {chapters: []};
    const mukundananda = chapterSources.mukundananda || {chapters: []};
    const commonChapter = (common.chapters || []).find((entry) => Number(entry.chapter_number) === chapter) || {};
    const mukChapter = (mukundananda.chapters || []).find((entry) => Number(entry.chapter_number) === chapter) || {};
    const commonByVerse = expandEntries(commonChapter.verses);
    const mukByVerse = expandEntries(mukChapter.verses);
    const vasukiByVerse = pickVasukiByVerse(vasukiMarkdown, vasukiManifest, chapter);
    const commonOverrides = chapter === 2 ? {
      42: {
        slok: 'यामिमां पुष्पितां वाचं प्रवदन्त्यविपश्चितः।\\n\\nवेदवादरताः पार्थ नान्यदस्तीति वादिनः।।2.42।।',
        transliteration: 'yāmimāṁ puṣhpitāṁ vāchaṁ pravadanty-avipaśhchitaḥ\\nveda-vāda-ratāḥ pārtha nānyad astīti vādinaḥ',
        wordMeaning: 'yām imām—all these; puṣhpitām—flowery; vācham—words; pravadanti—speak; avipaśhchitaḥ—those with limited understanding; veda-vāda-ratāḥ—attached to the flowery words of the Vedas; pārtha—Arjun, the son of Pritha; na anyat—no other; asti—is; iti—thus; vādinaḥ—advocate'
      },
      43: {
        slok: 'कामात्मानः स्वर्गपरा जन्मकर्मफलप्रदाम्।\\n\\nक्रियाविशेषबहुलां भोगैश्वर्यगतिं प्रति।।2.43।।',
        transliteration: 'kāmātmānaḥ swarga-parā janma-karma-phala-pradām\\nkriyā-viśheṣha-bahulāṁ bhogaiśhwarya-gatiṁ prati',
        wordMeaning: 'kāmātmānaḥ—desirous of sensual pleasure; swarga-parāḥ—aiming to achieve heavenly planets; janma-karma-phala-pradām—awarding high birth and fruitive results; kriyā-viśheṣha-bahulām—full of special ritualistic ceremonies; bhoga-aiśhwarya-gatim prati—toward enjoyment and sovereignty'
      }
    } : {};
    const data = Array.from({length: counts[chapter - 1]}, (_, index) => {
      const n = index + 1;
      const c = commonByVerse[n] || {};
      const m = mukByVerse[n] || {};
      const override = commonOverrides[n] || {};
      const commonRange = getSourceRange(c, n);
      const mukRange = getSourceRange(m, n);
      const hasTransliterationOverride = Object.prototype.hasOwnProperty.call(override, 'transliteration');
      const hasWordMeaningOverride = Object.prototype.hasOwnProperty.call(override, 'wordMeaning');
      const sridharaCommentary = vasukiByVerse[n] || null;
      const translatedCommentary = sridharaCommentary ? 'Śrīdhara commentary is loading.' : '';
      return {
        verse: n,
        slok: override.slok || pickSanskritVerse(c, n),
        transliteration: hasTransliterationOverride
          ? (override.transliteration || '')
          : (commonRange.start === n ? (c.transliteration || '') : ''),
        transliterationSourceUrl: verseUrl(n),
        wordMeaning: hasWordMeaningOverride
          ? (override.wordMeaning || pickWordMeaning(c, n))
          : pickWordMeaning(c, n),
        // The translation and word meanings come from the same pinned Gītā data release.
        // Individual verse transliteration records load only when a reader opens that disclosure.
        mukEnglish: m.translation || '',
        mukTranslationRange: mukRange,
        srid: sridharaCommentary,
        translatedCommentary
      };
    });
    renderChapter(data, {}, 'mukundananda');
  };

  load().catch(() => {
    root.innerHTML = '<p class="gita-no-source">This chapter could not be loaded. Please refresh and try again.</p>';
  });
})();