(()=>{
"use strict";
if(window.__vivekaSiteChrome)return;
window.__vivekaSiteChrome=true;
if(!window.__vivekaHideDevanagariRuns){
 window.__vivekaHideDevanagariRuns=true;
 const devanagari=/[\u0900-\u097f\u200c\u200d]+/u;
 const skipDevanagariText='script,style,noscript,template,textarea,title,svg,[lang$="-Deva"],[lang*="-Deva-"],.devanagari-hidden-text,.bp-sa,.gita-word-dev,.sb-devanagari,.sanskrit-source-only,.book-sanskrit,.sa-text,.sanskrit-text';
 const hideTextNode=node=>{
  const value=node.nodeValue||'';
  if(!devanagari.test(value)||!node.parentNode)return;
  const fragment=document.createDocumentFragment();let start=0;
  for(const match of value.matchAll(/[\u0900-\u097f\u200c\u200d]+/gu)){
   if(match.index>start)fragment.append(document.createTextNode(value.slice(start,match.index)));
   const hidden=document.createElement('span');hidden.className='devanagari-hidden-text';
   hidden.setAttribute('aria-hidden','true');hidden.textContent=match[0];fragment.append(hidden);
   start=match.index+match[0].length;
  }
  if(start<value.length)fragment.append(document.createTextNode(value.slice(start)));
  node.parentNode.replaceChild(fragment,node);
 };
 const hideIn=root=>{
  if(root.nodeType===Node.TEXT_NODE){hideTextNode(root);return}
  if(root.nodeType!==Node.ELEMENT_NODE&&root!==document.body)return;
  if(root.nodeType===Node.ELEMENT_NODE&&root.matches(skipDevanagariText))return;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,{
   acceptNode(node){
    if(node.nodeType===Node.ELEMENT_NODE){
     if(node.matches(skipDevanagariText))return NodeFilter.FILTER_REJECT;
     return NodeFilter.FILTER_SKIP;
    }
    return devanagari.test(node.nodeValue||'')?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;
   }
  });
  const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);nodes.forEach(hideTextNode);
 };
 const start=()=>{
  if(!document.body)return;hideIn(document.body);
  new MutationObserver(records=>records.forEach(record=>record.addedNodes.forEach(node=>{
   if(node.nodeType===Node.ELEMENT_NODE||node.nodeType===Node.TEXT_NODE)hideIn(node);
  }))).observe(document.body,{childList:true,subtree:true});
 };
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
}
const SITE="/advaita/";
const FAVICON=SITE+"favicon.svg";
const CSS=SITE+"assets/css/site-chrome.css?v=20261226-firehymn-chapter-1-1-13";

function addFavicon(){
  let icons=[...document.querySelectorAll('link[rel~="icon"]')];
  if(!icons.length){
    const icon=document.createElement("link");
    icon.rel="icon";
    icon.type="image/svg+xml";
    icon.href=FAVICON;
    document.head.append(icon);
    return;
  }
  icons.forEach(icon=>{
    icon.href=FAVICON;
    icon.type="image/svg+xml";
  });
}
function addStyles(){
  const homePage=!!document.body&&document.body.id==="home-directory";
  if(homePage){
    document.querySelectorAll('link[data-viveka-site-chrome],link[href*="site-chrome.css"]').forEach(node=>node.remove());
    return;
  }
  let link=document.querySelector('link[data-viveka-site-chrome],link[href*="site-chrome.css"]');
  const placeStyles=()=>{
    const homeStyles=document.querySelector('link[href*="home-library.css"]');
    if(homePage&&homeStyles&&homeStyles!==link){
      document.head.insertBefore(link,homeStyles);
      return;
    }
    document.head.append(link);
  };
  if(link){
    link.href=CSS;
    link.dataset.vivekaSiteChrome="true";
    placeStyles();
    return;
  }
  link=document.createElement("link");
  link.rel="stylesheet";
  link.href=CSS;
  link.dataset.vivekaSiteChrome="true";
  placeStyles();
}
function addFonts(){
  if(document.querySelector('link[data-viveka-site-fonts]'))return;
  const preconnect=document.createElement("link");
  preconnect.rel="preconnect";
  preconnect.href="https://fonts.googleapis.com";
  const preconnectFonts=document.createElement("link");
  preconnectFonts.rel="preconnect";
  preconnectFonts.href="https://fonts.gstatic.com";
  preconnectFonts.crossOrigin="anonymous";
  const link=document.createElement("link");
  link.rel="stylesheet";
  if(document.body?.classList.contains("fh-bhagavatam-firehymn-demo"))return;
  link.href="https://fonts.googleapis.com/css2?family=Merriweather:wght@400;500;600;700&family=Noto+Serif+Devanagari:wght@400;500;600&family=Vollkorn:wght@400;500;600;700&display=swap";
  link.dataset.vivekaSiteFonts="true";
  document.head.append(preconnect,preconnectFonts,link);
}
function placeDocsDesignLast(){
  if(!document.head)return;
  const docsStyle=document.querySelector('link[rel~="stylesheet"][href*="docs-design.css"]');
  if(!docsStyle)return;
  const styleNodes=[...document.head.querySelectorAll('link[rel~="stylesheet"],style')];
  if(styleNodes.length&&styleNodes[styleNodes.length-1]!==docsStyle)document.head.append(docsStyle);
}

function currentTitle(){
  const raw=(document.title||"").trim();
  const title=raw.replace(/\s*[|–—-]\s*(?:Viveka\s+Dṛṣṭi|Viveka\s+Drishti|Viveka\s+Drshti)(?:\s*[|–—-].*)?$/i,"").trim();
  return title||document.querySelector("main h1,h1")?.textContent?.replace(/\s+/g," ").trim()||"Current page";
}
function normalizedPath(){
  let path=location.pathname.replace(/\/index\.html$/i,"/").replace(/\.html$/i,"/");
  path=path.replace(/\/+$/,"");
  return path||"/";
}
function routeTitle(path){
  const chapter=path.match(/\/chapter-(\d+)$/i);
  if(chapter)return "Chapter "+chapter[1];
  if(/\/articles\/purana-analysis$/.test(path))return "Purana Attestation Heatmap";
  const chaturChapter=path.match(/\/books\/chaturvarnya\/chapter-(\d+)$/i);
  if(chaturChapter)return "Chapter "+chaturChapter[1];
  if(/\/books\/chaturvarnya$/.test(path))return "Chaturvarnya";
  if(/\/articles\/hinduism-on-women$/.test(path))return "Hinduism on Women";
  if(/\/articles\/mulamadhyamakakarika-with-chandrakirti\/sources$/.test(path))return "Text sources";
  if(/\/articles\/mulamadhyamakakarika-with-chandrakirti\/reader$/.test(path))return "Reader";
  if(/\/articles\/mulamadhyamakakarika-with-chandrakirti$/.test(path))return "Mūlamadhyamakakārikā";
  if(/\/books\/adi-shankaracharya\/book-contents$/.test(path))return "Contents";
  if(/\/books\/adi-shankaracharya\/stotrams$/.test(path))return "Advaita Stotrams";
  if(/\/pages\/purana-library$/.test(path))return "Purāṇa Library";
  if(/\/search$/.test(path))return "Search";
  return currentTitle();
}
function subjectCrumb(path){
  if(/\/articles\/(?:hinduism-on-women|varna-vicara|a-shashtric-lens-of-varna-part-one|a-defence-of-the-manusmriti|meat-eating-in-hinduism-through-the-lens-of-shastra|bhavisya-purana-addresses-varna-system)(?:\/|$)/.test(path))return {label:"Defending Dharma",href:SITE+"#dharma"};
  if(/\/articles\/(?:a-vaishnava-lens-on-vishnu-as-the-supreme-deity|a-shaiva-lens-on-shiva-as-the-supreme-deity|a-case-for-the-scriptural-validity-of-the-agamas)(?:\/|$)/.test(path))return {label:"Theology & Scriptural Authority",href:SITE+"#theology"};
  if(/\/(?:articles\/practical-guide-to-learning-sanskrit)(?:\/|$)/.test(path))return {label:"Learn Sanskrit",href:SITE+"#study-resources"};
  if(/\/articles\/(?:purana-analysis|on-the-lack-of-steppe-ancestry-and-haplogroups-in-ancient-iranians|compilation-of-peer-reviewed-citations-against-aryan-migration-theory)(?:\/|$)/.test(path))return {label:"History & Indology",href:SITE+"#indology"};
  if(/\/pages\/introduction-to-hinduism(?:\/|$)/.test(path))return {label:"Defending Dharma",href:SITE+"#dharma"};
  if(/\/articles\/scripture(?:\/|$)/.test(path))return {label:"Scriptures",href:SITE+"#shastras"};
  return null;
}
function makeCrumbs(path){
  if(path==="/advaita")return [];
  const home={label:"Home",href:SITE};
  const title=routeTitle(path);
  const subject=subjectCrumb(path);
  if(subject)return [home,subject,{label:title}];
  if(/\/pages\/purana-library$/.test(path))return [home,{label:title}];
  if(/\/books\/adi-shankaracharya\/book-contents$/.test(path))return [home,{label:"Advaita texts",href:SITE+"books/adi-shankaracharya/"},{label:"Contents"}];
  if(/\/articles\/mulamadhyamakakarika-with-chandrakirti(?:\/|$)/.test(path)){
    const parent="/advaita/articles/mulamadhyamakakarika-with-chandrakirti/";
    const chapter=path.match(/\/chapter-(\d+)$/i);
    const items=[home,{label:"Eastern Philosophy",href:SITE+"pages/introduction-to-eastern-philosophy/"},{label:"Mūlamadhyamakakārikā",href:parent}];
    if(chapter)items.push({label:"Chapter "+chapter[1]});
    else if(/\/sources$/.test(path))items.push({label:"Text sources"});
    else if(/\/reader$/.test(path))items.push({label:"Reader"});
    return items;
  }
  if(/\/articles\/purana-analysis$/.test(path))
    return [home,{label:"Purana Library",href:SITE+"pages/purana-library/"},{label:title}];
  if(/\/articles\/hinduism-on-women$/.test(path))
    return [home,{label:"Introduction to Hinduism",href:SITE+"pages/introduction-to-hinduism/"},{label:title}];
    if(/\/search$/.test(path))
    return [home,{label:"Search"}];
  if(/\/articles\/(?:bhavishya-purana-|bhavisya-purana-addresses-varna-system|vishnu-purana-|srimad-bhagavatam-)/.test(path)||
     /\/pages\/(?:purana-library|vishnu-purana|bhagavatam-with-sridhara-bhasya|bhavishya-purana)/.test(path))
    return [home,{label:"Purana Library",href:SITE+"pages/purana-library/"},{label:title}];
  if(/\/(?:articles\/bhagavad-gita-chapter-|pages\/bhagavad-gita)/.test(path))
    return [home,{label:"Bhagavad Gita",href:SITE+"pages/bhagavad-gita/"},{label:title}];
  if(/\/books\/chaturvarnya(?:\/|$)/.test(path)){
    const chapter=path.match(/\/books\/chaturvarnya\/chapter-(\d+)$/i);
    const items=[home,{label:"Chaturvarnya",href:SITE+"books/chaturvarnya/"}];
    if(chapter)items.push({label:"Chapter "+chapter[1]});
    else items[1]={label:"Chaturvarnya"};
    return items;
  }
  if(/\/books(?:\/|$)/.test(path)){
    const bookIndex=SITE+"books/adi-shankaracharya/";
    return [home,{label:"Advaita Texts",href:bookIndex},{label:title}];
  }
  if(/\/articles\/varna-vicara$/.test(path)||/\/articles\/a-shashtric-lens-of-varna/.test(path))
    return [home,{label:"Defending Dharma",href:SITE+"#documents"},{label:title}];
  if(/\/articles(?:\/|$)/.test(path))
    return [home,{label:"Defending Dharma",href:SITE+"#documents"},{label:title}];
  if(/\/pages(?:\/|$)/.test(path))
    return [home,{label:"Sections",href:SITE},{label:title}];
  if(path==="/advaita/books"||path==="/advaita/books/adi-shankaracharya")
    return [home,{label:"Advaita Texts"}];
  return [home,{label:title}];
}
const TITLE_PAIRS={"A Vaishnava lens on Vishnu as the supreme deity":"वैष्णवदृष्ट्या विष्णोः परात्परत्वम्","A Vaishnava Lens on Vishnu as the Supreme Deity":"वैष्णवदृष्ट्या विष्णोः परात्परत्वम्","A Scripture-Based Case for the Supremacy of Shiva":"शिवस्य परात्परत्वे शास्त्रीयप्रमाणम्","Meat-eating in Hinduism through the lens of Shastra":"शास्त्रदृष्ट्या हिन्दुधर्मे मांसभक्षणम्","Panchadasi":"पञ्चदशी","Upadesha Sahasri":"उपदेशसाहस्री","Drig Drishya Viveka":"दृग्दृश्यविवेकः","Brahmajnanavali Mala":"ब्रह्मज्ञानावलीमाला","Naishkarmya Siddhi":"नैष्कर्म्यसिद्धिः","Mandukya Karika":"माण्डूक्यकारिका","A Practical Guide to Learning Sanskrit":"संस्कृताध्ययनस्य व्यवहारोपायः","Against the Aryan Migration Theory":"आर्यप्रवाससिद्धान्तस्य प्रतिवादः","Other books":"अन्यग्रन्थाः","Bhaviṣya Purāṇa — Brāhmaparvan 181–189":"भविष्यपुराणम् — ब्रह्मपर्वणः १८१–१८९ अध्यायाः","Bhaviṣya Purāṇa — Madhyamaparvan":"भविष्यपुराणम् — मध्यमपर्व","Bhaviṣya Purāṇa — Uttaraparvan":"भविष्यपुराणम् — उत्तरपर्व","Bhaviṣya Purāṇa — Pratisargaparvan":"भविष्यपुराणम् — प्रतिसर्गपर्व","Bhaviṣya Purāṇa · Chapter map":"भविष्यपुराणम् — अध्यायानुक्रमः","Mārkaṇḍeya Purāṇa · Chapter map":"मार्कण्डेयपुराणम् — अध्यायानुक्रमः","Śrīmad Bhāgavatam — Second Canto":"श्रीमद्भागवतम् — द्वितीयस्कन्धः","Śrīmad Bhāgavatam — Tenth Canto":"श्रीमद्भागवतम् — दशमस्कन्धः","Śrī Sadvarṇārthaprakāśinī":"श्रीसद्वर्णार्थप्रकाशिनी","Chapters 39–44":"अध्यायाः ३९–४४","Search this site":"अत्रान्वेषणम्","A Scripture-Based Case for Viṣṇu Supremacy":"विष्णोः परात्परत्वे शास्त्रीयप्रमाणम्","A Scripture-Based Case for the Supremacy of Śiva":"शिवस्य परात्परत्वे शास्त्रीयप्रमाणम्","A Scripture-Based Case for the Validity of the Āgamas":"आगमानां शास्त्रीयप्रामाण्यम्","A Vaiṣṇava Lens on Viṣṇu as the Supreme Deity":"वैष्णवदृष्ट्या विष्णोः परात्परत्वम्","Advaita Stotrams":"अद्वैतस्तोत्राणि","Advaita Treatises":"अद्वैतप्रकरणानि","An Index of Hindu Scripture":"हिन्दुशास्त्राणाम् अनुक्रमणिका","Bhagavad Gītā Śrīdhara Bhāṣya":"श्रीमद्भगवद्गीता — श्रीधरभाष्यम्","Bhaviṣya Purāṇa Brāhmaparvan":"भविष्यपुराणम् — ब्रह्मपर्व","Bhaviṣya Purāṇa Brāhmaparvan Chapter Index":"भविष्यपुराणस्य ब्रह्मपर्वणः अध्यायानुक्रमणिका","Bhaviṣya Purāṇa Chapter 1 Introduction":"भविष्यपुराणस्य प्रथमाध्यायस्य परिचयः","Bhaviṣya Purāṇa Chapter Concordance":"भविष्यपुराणाध्यायसाम्यसूची","Bhaviṣya Purāṇa English Translation":"भविष्यपुराणम् — आङ्ग्लानुवादः","Bhāgavatam Canto 10 with Śrīdhara Svāmī":"श्रीमद्भागवतम् — दशमस्कन्धः, श्रीधरस्वामिव्याख्यासहितः","Bhāgavatam Canto 11 reader":"एकादशस्कन्धपाठः","Bhāgavatam Canto 12 reader":"द्वादशस्कन्धपाठः","Bhāgavatam Canto 2 with Śrīdhara Svāmī":"श्रीमद्भागवतम् — द्वितीयस्कन्धः, श्रीधरस्वामिव्याख्यासहितः","Bhāgavatam with Śrīdhara Bhāṣya":"श्रीमद्भागवतम् — श्रीधरभाष्यसहितम्","Bhāgavatam with Śrīdhara Bhāṣya Cantos 1–12":"श्रीमद्भागवतम् — श्रीधरभाष्यसहितम् (१–१२ स्कन्धाः)","Brahmasiddhi by Maṇḍana Miśra":"ब्रह्मसिद्धिः — मण्डनमिश्रकृता","Chapter I Arjuna Viṣāda Yoga Arjuna’s Despondency":"अर्जुनविषादयोगः","Chapter II Sāṅkhya Yoga The Yoga of Knowledge":"साङ्ख्ययोगः","Chapter III Karma Yoga The Yoga of Action":"कर्मयोगः","Chapter IV Jñāna Karma Sannyāsa Yoga Knowledge and Renunciation of Action":"ज्ञानकर्मसंन्यासयोगः","Chapter V Karma Sannyāsa Yoga The Yoga of Renunciation":"कर्मसंन्यासयोगः","Chapter VI Ātma Saṃyama Yoga The Yoga of Meditation":"आत्मसंयमयोगः","Chapter VII Jñāna Vijñāna Yoga Knowledge and Realization":"ज्ञानविज्ञानयोगः","Chapter VIII Akṣara Brahma Yoga The Imperishable Brahman":"अक्षरब्रह्मयोगः","Chapter IX Rāja Vidyā Rāja Guhya Yoga Royal Knowledge and Royal Secret":"राजविद्याराजगुह्ययोगः","Chapter X Vibhūti Yoga Divine Glories":"विभूतियोगः","Chapter XI Viśvarūpa Darśana Yoga The Vision of the Universal Form":"विश्वरूपदर्शनयोगः","Chapter XII Bhakti Yoga Devotion":"भक्तियोगः","Chapter XIII Kṣetra Kṣetrajña Vibhāga Yoga The Field and the Knower":"क्षेत्रक्षेत्रज्ञविभागयोगः","Chapter XIV Guṇatraya Vibhāga Yoga The Three Guṇas":"गुणत्रयविभागयोगः","Chapter XV Puruṣottama Yoga The Supreme Person":"पुरुषोत्तमयोगः","Chapter XVI Daivāsura Sampad Vibhāga Yoga Divine and Demonic Qualities":"दैवासुरसम्पद्विभागयोगः","Chapter XVII Śraddhātraya Vibhāga Yoga The Threefold Faith":"श्रद्धात्रयविभागयोगः","Chapter XVIII Mokṣa Sannyāsa Yoga Liberation through Renunciation":"मोक्षसंन्यासयोगः","Compilation of Peer-Reviewed Citations Against Aryan Migration Theory":"आर्यप्रवाससिद्धान्तस्य प्रतिवादे समीक्षितसन्दर्भसङ्कलनम्","Dṛg-dṛśya-viveka by Bhāratī Tīrtha":"दृग्दृश्यविवेकः — भारतीतीर्थकृतः","Hinduism on Women Scriptural Analysis of Women’s Dharma":"हिन्दुधर्मे स्त्रीधर्मस्य शास्त्रीयविश्लेषणम्","Indology":"भारतविद्या","Introduction to Eastern Philosophy":"प्राच्यदर्शनपरिचयः","Introduction to Hinduism":"हिन्दुधर्मपरिचयः","Meat-eating in Hinduism through the lens of Śāstra":"शास्त्रदृष्ट्या हिन्दुधर्मे मांसभक्षणम्","Mūlamadhyamakakārikā with Candrakīrti’s Commentary":"मूलमध्यमककारिका — चन्द्रकीर्तिव्याख्यासह","Naiṣkarmyasiddhi by Sureśvara":"नैष्कर्म्यसिद्धिः — सुरेश्वरकृता","On the Lack of Steppe Ancestry and Haplogroups in Ancient Iranians":"प्राचीनपारसीकेषु स्तेपीयपूर्वजत्वस्य हैप्लोग्रूपाणां च अभावः","Pratisargaparvan Four-Part Chapter Index":"प्रतिसर्गपर्वणः चतुर्भागीयाध्यायानुक्रमणिका","Purāṇa Attestation Heatmap":"पुराणसाक्ष्यतापचित्रम्","Purāṇa Library":"पुराणग्रन्थालयः","Purāṇa Research Index":"पुराणानुसन्धानानुक्रमणिका","Short Advaita Texts":"अद्वैतलघुग्रन्थाः","Stotrams and Hymns by Ādi Śaṅkara":"आदिशङ्कराचार्यकृतानि स्तोत्राणि","Tattvabodha by Ādi Śaṅkara":"तत्त्वबोधः — आदिशङ्करकृतः","Vedāntasāra by Sadānanda Yogīndra":"वेदान्तसारः — सदानन्दयोगीन्द्रकृतः","Bhagavad Gītā — Śrīdhara Bhāṣya":"भगवद्गीता — श्रीधरभाष्यम्","Bhaviṣya Purāṇa — English Translation":"भविष्यपुराणम् — आङ्ग्लानुवादः","Śrīmad Bhāgavatam — Śrīdhara Bhāṣya":"श्रीमद्भागवतम् — श्रीधरभाष्यम्","Viṣṇu Purāṇa — Śrīdhara Bhāṣya":"विष्णुपुराणम् — श्रीधरभाष्यम्","Viṣṇu Purāṇa Śrīdhara Bhāṣya":"विष्णुपुराणम् — श्रीधरभाष्यम्","Ātmabodha by Ādi Śaṅkara":"आत्मबोधः — आदिशङ्करकृतः","Śrīmad Bhāgavatam Śrīdhara Bhāṣya":"श्रीमद्भागवतम् — श्रीधरभाष्यम्","Home":"मुखपृष्ठम्","Back":"पूर्वपृष्ठम्","Writings":"लेखाः","Advaita texts":"अद्वैतग्रन्थाः","Advaita Texts":"अद्वैतग्रन्थाः","Advaita Vedānta Portal":"अद्वैतवेदान्तः","Purāṇas":"पुराणानि","Search":"अन्वेषणम्","Search results":"अन्वेषणपरिणामाः","Text sources":"पाठस्रोतांसि","Reader":"पाठः","Eastern Philosophy":"प्राच्यदर्शनम्","Sections":"विभागाः","Viveka Dṛṣṭi":"विवेकदृष्टिः","Bhagavad Gītā":"श्रीमद्भगवद्गीता","Varṇa":"वर्णः","Chaturvarnya":"चातुर्वर्ण्यम्","Hinduism on Women":"हिन्दुधर्मे स्त्रीधर्मः","Mūlamadhyamakakārikā":"मूलमध्यमककारिका","Analysis of Texts":"ग्रन्थविश्लेषणम्","Documents":"निबन्धाः","Reference sections":"सन्दर्भविभागाः","Short Texts (under 50 verses)":"लघुग्रन्थाः","Summaries and Explanations (over 50 verses)":"सारव्याख्यानानि","Stotrams and Hymns":"स्तोत्राणि च स्तुतयः","Purāṇa Research":"पुराणानुसन्धानम्","Śrīmad Bhāgavatam":"श्रीमद्भागवतम्","Bhaviṣya Purāṇa":"भविष्यपुराणम्","Related Scripture":"सम्बद्धशास्त्राणि","Archaeogenetics and Migration":"पुरातनवंशविज्ञानं जनप्रवासश्च","Textual Reference":"ग्रन्थसन्दर्भः","Purāṇa Studies":"पुराणाध्ययनम्","Theology and Interpretation":"ईश्वरमीमांसा तथा व्याख्या","Varṇa-vicāra":"वर्णविचारः","A Śāstric Lens of Varṇa — Part One":"वर्णविषये शास्त्रीयदृष्टिः — प्रथमभागः","Introduction":"परिचयः","Sources":"स्रोतांसि","Contents":"विषयसूची","Tattvabodha":"तत्त्वबोधः","Chapters and sections":"अध्यायाः तथा विभागाः","Opening invocation":"मङ्गलाचरणम्","Purpose of the teaching":"उपदेशप्रयोजनम्","The four preparations":"साधनचतुष्टयम्","Discernment":"विवेकः","Dispassion":"वैराग्यम्","The sixfold discipline":"षट्सम्पत्तिः","Śama — calm of mind":"शमः — मनोनिग्रहः","Dama — restraint of the senses":"दमः — इन्द्रियनिग्रहः","Uparama — steady conduct":"उपरतिः — स्वधर्मनिष्ठा","Titikṣā — forbearance":"तितिक्षा — सहनशीलता","Śraddhā — trust in the teaching":"श्रद्धा — शास्त्रवाक्यविश्वासः","Samādhāna — collected attention":"समाधानम् — चित्तैकाग्रता","Mumukṣutva — the desire for liberation":"मुमुक्षुत्वम् — मोक्षेच्छा","Inquiry into reality":"तत्त्वविचारः","The Self — definition":"आत्मनः स्वरूपम्","The gross body":"स्थूलशरीरम्","The subtle body":"सूक्ष्मशरीरम्","The organs of perception":"ज्ञानेन्द्रियाणि","The organs of action":"कर्मेन्द्रियाणि","The causal body":"कारणशरीरम्","The three states":"अवस्थात्रयम्","Waking and dreaming":"जाग्रत्स्वप्नौ","Deep sleep":"सुषुप्तिः","The five sheaths":"पञ्चकोशाः","The food sheath":"अन्नमयकोशः","The vital-air sheath":"प्राणमयकोशः","The mental sheath":"मनोमयकोशः","The intellect sheath":"विज्ञानमयकोशः","The bliss sheath and the five sheaths":"आनन्दमयकोशः तथा पञ्चकोशाः","The Self is distinct from the sheaths":"आत्मा कोशेभ्यो भिन्नः","The Self as existence, awareness, and fullness":"सच्चिदानन्दरूपः आत्मा","Māyā and the twenty-four principles":"माया च चतुर्विंशतितत्त्वानि","The five elements":"पञ्चमहाभूतानि","Sattva and the sense organs":"सत्त्वं ज्ञानेन्द्रियाणि च","The inner instrument":"अन्तःकरणम्","Rajas and the organs of action":"रजः कर्मेन्द्रियाणि च","Tamas and fivefold combination":"तमः पञ्चीकरणं च","The body and the universe":"शरीरं विश्वं च","The individual and the Lord":"जीवेश्वरौ","That thou art":"तत्त्वमसि","The liberated person while living":"जीवन्मुक्तः","The three kinds of action":"कर्मणां त्रिविधता","Freedom from action and the fruit of knowledge":"कर्मक्षयः ज्ञानफलं च","Final teaching and colophon":"उपसंहारः","By Ādi Śaṅkara":"आदिशङ्कराचार्यः","Dṛg-dṛśya-viveka":"दृग्दृश्यविवेकः","Ātmabodha":"आत्मबोधः","Aparokṣānubhūti":"अपरोक्षानुभूतिः","Aparokṣānubhūti by Ādi Śaṅkara":"अपरोक्षानुभूतिः — आदिशङ्करकृता","Māṇḍūkyakārikā":"माण्डूक्यकारिका","Māṇḍūkyakārikā by Gauḍapāda":"माण्डूक्यकारिका — गौडपादकृता","Vedāntasāra":"वेदान्तसारः","Ekaślokī":"एकश्लोकी","Upadeśapañcakam (Sādhanapañcakam)":"उपदेशपञ्चकम् (साधनपञ्चकम्)","Pañcīkaraṇa-prakaraṇa":"पञ्चीकरणप्रकरणम्","Daśaślokī":"दशश्लोकी","Brahmajñānāvalīmālā":"ब्रह्मज्ञानावलीमाला","Advaitamakaranda":"अद्वैतमकरन्दः","Ātmavidyāvilāsa":"आत्मविद्याविलासः","Brahmasiddhi":"ब्रह्मसिद्धिः","Naiṣkarmyasiddhi":"नैष्कर्म्यसिद्धिः","Vivekacūḍāmaṇi":"विवेकचूडामणिः","Upadeśasāhasrī":"उपदेशसाहस्री","Sarvavedāntasiddhāntasārasaṅgraha":"सर्ववेदान्तसिद्धान्तसारसङ्ग्रहः","Pañcadaśī":"पञ्चदशी","Advaitapañcaratnam":"अद्वैतपञ्चरत्नम्","Kāśīpañcakam":"काशीपञ्चकम्","Manīṣāpañcakam":"मनीषापञ्चकम्","Māyāpañcakam":"मायापञ्चकम्","Yatipañcakam":"यतिपञ्चकम्","Nirvāṇaṣaṭkam":"निर्वाणषट्कम्","Viṣṇu Ṣaṭpadī Stotram":"विष्णुषट्पदीस्तोत्रम्","Śrī Dakṣiṇāmūrtyaṣṭakam":"श्रीदक्षिणामूर्त्यष्टकम्","Hastāmalaka-stotram":"हस्तामलकस्तोत्रम्","Bhajagovindam (Mohamudgara)":"भजगोविन्दम् (मोहमुद्गरः)","Ekaślokī by Ādi Śaṅkara":"एकश्लोकी — आदिशङ्करकृता","Upadeśapañcakam (Sādhanapañcakam) by Ādi Śaṅkara":"उपदेशपञ्चकम् (साधनपञ्चकम्) — आदिशङ्करकृतम्","Pañcīkaraṇa-prakaraṇa by Ādi Śaṅkara":"पञ्चीकरणप्रकरणम् — आदिशङ्करकृतम्","Daśaślokī by Ādi Śaṅkara":"दशश्लोकी — आदिशङ्करकृता","Brahmajñānāvalīmālā by Ādi Śaṅkara":"ब्रह्मज्ञानावलीमाला — आदिशङ्करकृता","Advaitamakaranda by Lakṣmīdhara Kavi":"अद्वैतमकरन्दः — लक्ष्मीधरकविकृतः","Ātmavidyāvilāsa by Sadāśiva Brahmendra":"आत्मविद्याविलासः — सदाशिवब्रह्मेन्द्रकृतः","Vivekacūḍāmaṇi by Ādi Śaṅkara":"विवेकचूडामणिः — आदिशङ्करकृता","Upadeśasāhasrī by Ādi Śaṅkara":"उपदेशसाहस्री — आदिशङ्करकृता","Sarvavedāntasiddhāntasārasaṅgraha by Ādi Śaṅkara":"सर्ववेदान्तसिद्धान्तसारसङ्ग्रहः — आदिशङ्करकृतः","Pañcadaśī by Vidyāraṇya":"पञ्चदशी — विद्यारण्यकृता","Advaitapañcaratnam by Ādi Śaṅkara":"अद्वैतपञ्चरत्नम् — आदिशङ्करकृतम्","Kāśīpañcakam by Ādi Śaṅkara":"काशीपञ्चकम् — आदिशङ्करकृतम्","Manīṣāpañcakam by Ādi Śaṅkara":"मनीषापञ्चकम् — आदिशङ्करकृतम्","Māyāpañcakam by Ādi Śaṅkara":"मायापञ्चकम् — आदिशङ्करकृतम्","Yatipañcakam by Ādi Śaṅkara":"यतिपञ्चकम् — आदिशङ्करकृतम्","Nirvāṇaṣaṭkam by Ādi Śaṅkara":"निर्वाणषट्कम् — आदिशङ्करकृतम्","Viṣṇu Ṣaṭpadī Stotram by Ādi Śaṅkara":"विष्णुषट्पदीस्तोत्रम् — आदिशङ्करकृतम्","Śrī Dakṣiṇāmūrtyaṣṭakam by Ādi Śaṅkara":"श्रीदक्षिणामूर्त्यष्टकम् — आदिशङ्करकृतम्","Hastāmalaka-stotram by Hastāmalaka":"हस्तामलकस्तोत्रम् — हस्तामलककृतम्","Bhajagovindam (Mohamudgara) by Ādi Śaṅkara":"भजगोविन्दम् (मोहमुद्गरः) — आदिशङ्करकृतम्"};
function normalizeLabel(value){return String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[-–—:.,'’·()]/g," ").replace(/\s+/g," ").trim().toLowerCase();}
const TITLE_INDEX=new Map(Object.entries(TITLE_PAIRS).map(([english,devanagari])=>[normalizeLabel(english),devanagari]));
function devanagariFor(english){
 const key=normalizeLabel(english), mapped=TITLE_INDEX.get(key);
 if(mapped)return mapped;
 const chapter=key.match(/^chapter (\d+)$/);
 const chapterContents=key.match(/^chapter (\d+) contents$/);
 if(chapterContents)return "अध्यायः "+chapterContents[1].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)])+" — विषयसूची";
 const canto=key.match(/^(?:bhagavatam )?canto (\d+)(?: reader)?$/);
 if(canto){const ordinal={1:"प्रथमस्कन्धः",2:"द्वितीयस्कन्धः",3:"तृतीयस्कन्धः",4:"चतुर्थस्कन्धः",5:"पञ्चमस्कन्धः",6:"षष्ठस्कन्धः",7:"सप्तमस्कन्धः",8:"अष्टमस्कन्धः",9:"नवमस्कन्धः",10:"दशमस्कन्धः",11:"एकादशस्कन्धः",12:"द्वादशस्कन्धः"};if(ordinal[Number(canto[1])])return ordinal[Number(canto[1])];}
 const range=key.match(/^chapters? (\d+) (?:to )?(\d+)$/);
 if(range)return "अध्यायाः "+range[1].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)])+"–"+range[2].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)]);
 const mmk=key.match(/^mmk (\d+)\s+(\d+)/);
 if(mmk)return "मूलमध्यमककारिका "+mmk[1].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)])+"."+mmk[2].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)]);
 return chapter?"अध्यायः "+chapter[1].replace(/\d/g,d=>"०१२३४५६७८९"[Number(d)]):null;
}
const ORIGINAL_TITLE_ALIASES=new Map([["Panchadasi","Pañcadaśī"],["Upadesha Sahasri","Upadeśasāhasrī"],["Drig Drishya Viveka","Dṛg-dṛśya-viveka"],["Brahmajnanavali Mala","Brahmajñānāvalīmālā"],["Naishkarmya Siddhi","Naiṣkarmyasiddhi"],["Mandukya Karika","Māṇḍūkyakārikā"]].map(([alias,title])=>[normalizeLabel(alias),title]));
function originalTitleFor(value){
 const raw=String(value||"").replace(/\s+/g," ").trim();
 if(normalizeLabel(raw)===normalizeLabel("Viveka Dṛṣṭi"))return "Vivekadṛṣṭiḥ";
 const alias=ORIGINAL_TITLE_ALIASES.get(normalizeLabel(raw));
 if(alias)return alias;
 const title=raw.replace(/\s+by\s+[^—–]+$/i,"").trim();
 return title!==raw&&TITLE_INDEX.has(normalizeLabel(title))?title:raw;
}
const ORIGINAL_TEXT_TITLES=new Set([
 "Bhaviṣya Purāṇa — Brāhmaparvan 181–189","Bhaviṣya Purāṇa — Madhyamaparvan","Bhaviṣya Purāṇa — Pratisargaparvan","Bhaviṣya Purāṇa — Uttaraparvan","Śrīmad Bhāgavatam — Second Canto","Śrīmad Bhāgavatam — Tenth Canto","Śrī Sadvarṇārthaprakāśinī","Aparokṣānubhūti","Ātmabodha","Ātmavidyāvilāsa","Bhagavad Gītā","Bhagavad Gītā Śrīdhara Bhāṣya",
 "Bhagavad Gītā — Śrīdhara Bhāṣya","Bhaviṣya Purāṇa","Bhāgavatam Canto 10 with Śrīdhara Svāmī",
 "Bhāgavatam Canto 2 with Śrīdhara Svāmī","Bhāgavatam with Śrīdhara Bhāṣya",
 "Bhāgavatam with Śrīdhara Bhāṣya Cantos 1–12","Brahmasiddhi","Dṛg-dṛśya-viveka","Ekaślokī",
 "Hastāmalaka-stotram","Māṇḍūkyakārikā","Mūlamadhyamakakārikā","Naiṣkarmyasiddhi",
 "Nirvāṇaṣaṭkam","Pañcadaśī","Pañcīkaraṇa-prakaraṇa","Śrī Dakṣiṇāmūrtyaṣṭakam",
 "Śrīmad Bhāgavatam","Śrīmad Bhāgavatam — Śrīdhara Bhāṣya","Tattvabodha","Vedāntasāra",
 "Viṣṇu Purāṇa","Viṣṇu Purāṇa — Śrīdhara Bhāṣya","Advaitamakaranda",
 "Upadeśapañcakam (Sādhanapañcakam)","Daśaślokī","Brahmajñānāvalīmālā",
 "Upadeśasāhasrī","Sarvavedāntasiddhāntasārasaṅgraha","Advaitapañcaratnam",
 "Kāśīpañcakam","Manīṣāpañcakam","Māyāpañcakam","Yatipañcakam","Nirvāṇaṣaṭkam",
 "Viṣṇu Ṣaṭpadī Stotram","Bhajagovindam (Mohamudgara)","Vivekacūḍāmaṇi","Vivekadṛṣṭiḥ",
 "Pañcīkaraṇa-prakaraṇa","Hastāmalaka-stotram","Śrīmad Bhāgavatam Śrīdhara Bhāṣya"
].map(normalizeLabel));
function isOriginalSanskritTitle(value){
 return ORIGINAL_TEXT_TITLES.has(normalizeLabel(originalTitleFor(value)));
}
function stackLabel(element,original,devanagari,mode="english"){
 if(!element||!original||!devanagari)return;
 const originalMode=mode==="original";
 if(!originalMode){
  if(element.dataset.vdLabelMode==="english"&&element.dataset.vdOriginal===original&&!element.querySelector(".vd-label-dev"))return;
  element.textContent=original;
  element.dataset.vdOriginal=original;
  element.dataset.vdBilingual="false";
  element.dataset.vdLabelMode="english";
  return;
 }
 if(element.dataset.vdBilingual==="true")return;
 const roman=document.createElement("span");
 roman.className="vd-label-iast";
 roman.lang="sa-Latn";
 roman.textContent=original;
 const sa=document.createElement("span");
 sa.className="vd-label-dev";
 sa.lang="sa-Deva";
 sa.textContent=devanagari;
 element.dataset.vdOriginal=original;
 element.dataset.vdBilingual="true";
 element.dataset.vdLabelMode="original";
 element.replaceChildren(sa,roman);
}
function stackOriginalDirectoryEntry(element){
 if(!element||element.dataset.vdBilingual==="true")return false;
 const title=element.querySelector(".ad-entry-title");
 if(!title)return false;
 const original=originalTitleFor(title.textContent);
 const devanagari=devanagariFor(original);
 if(!original||!devanagari)return false;
 const line=document.createElement("span");line.className="ad-entry-original";
 const sa=document.createElement("span");sa.className="ad-entry-original-dev";sa.lang="sa-Deva";sa.textContent=devanagari;
 const separator=document.createElement("span");separator.className="ad-entry-original-separator";separator.setAttribute("aria-hidden","true");separator.textContent=" · ";
 const iast=document.createElement("span");iast.className="ad-entry-original-iast";iast.lang="sa-Latn";iast.textContent=original;
 line.append(sa,separator,iast);
 element.dataset.vdBilingual="true";element.dataset.vdLabelMode="original";element.replaceChildren(line);
 return true;
}
function syncReaderDisclosure(details){
 const summary=details&&details.querySelector(":scope > summary");
 if(!summary)return;
 summary.querySelectorAll(".gita-sridhara-preview").forEach(node=>node.remove());
 const label=summary.textContent.replace(/\s+/g," ").trim();
 if(/^word\s*[-–]?\s*for\s*[-–]?\s*word(?:\s+(?:translation|meaning))?$/i.test(label)){
  if(label!=="Word for Word")summary.textContent="Word for Word";
 }else if(/^transliteration$/i.test(label)&&label!=="Transliteration"){
  summary.textContent="Transliteration";
 }else if(/^(?:show|hide)\s+sanskrit$/i.test(label)){
  const stateLabel=details.open?"Hide Sanskrit":"Show Sanskrit";
  if(label!==stateLabel)summary.textContent=stateLabel;
 }
 summary.setAttribute("aria-expanded",String(details.open));
}
function normalizeReaderControls(scope){
 const root=scope&&scope.nodeType===1?scope:(document.querySelector("main.site-main")||document.body);
 const details=[...(root.matches&&root.matches("details")?[root]:[]),...root.querySelectorAll("details")];
 details.forEach(syncReaderDisclosure);
 const buttons=[...(root.matches&&root.matches('.bp-reader-toggle[data-bp-view="word-for-word"]')?[root]:[]),...root.querySelectorAll('.bp-reader-toggle[data-bp-view="word-for-word"]')];
 buttons.forEach(button=>{if(button.textContent.trim()!=="Word for Word")button.textContent="Word for Word";});
}
function bindReaderDisclosureState(){
 if(window.__vivekaReaderDisclosureState)return;
 window.__vivekaReaderDisclosureState=true;
 document.addEventListener("toggle",event=>{
  const details=event.target;
  if(details&&details.matches&&details.matches("details"))syncReaderDisclosure(details);
 },true);
}
function applyPageLabels(scope){
 const root=scope&&scope.nodeType===1?scope:(document.querySelector("main.site-main")||document.body);
 normalizeReaderControls(root);
 const selector="h1,h2,.hp-section-title,.shankara-card strong,.shankara-author,.shankara-section-heading,a,.site-footer p";
 const elements=[...(root.matches&&root.matches(selector)?[root]:[]),...root.querySelectorAll(selector)];
 elements.forEach(element=>{
  if(element.closest(".vd-global-header,.vd-topic-directory,.vd-docs-sidebar,.hp-home")||element.dataset.vdBilingual==="true")return;
  if(element.matches("a")&&element.querySelector(".shankara-card strong"))return;
  let target=element;
  if(!element.matches("a")){const link=element.querySelector(":scope > a");if(link)target=link;}
  if(target.dataset.vdBilingual==="true")return;
  if(document.body.classList.contains("ad-shankar-index-page")&&target.matches(".ad-entry-link")&&stackOriginalDirectoryEntry(target))return;
  if(target.querySelector('[lang^="sa-Deva"],[lang^="sa-Latn"],[lang^="hi-Deva"],.catalog-dev,.catalog-iast,.chapter-name,.chapter-iast,.ad-title-dev,.ad-title-en,.ad-entry-original,.purana-name-dev,.purana-name-iast'))return;
  const raw=target.textContent.replace(/\s+/g," ").trim();
  if(!raw||target.querySelector("img,svg,button,small,sup,sub,.sr-only"))return;
  const devanagari=devanagariFor(raw);
  if(devanagari){
   const original=originalTitleFor(raw);
   stackLabel(target,original,devanagariFor(original)||devanagari,isOriginalSanskritTitle(original)?"original":"english");
  }
 });
}

function addLink(parent,href,label,current){
  const li=document.createElement("li");
  if(href){
    const a=document.createElement("a");
    a.href=href;
    a.textContent=label;
    const devanagari=devanagariFor(label);
    if(devanagari)stackLabel(a,label,devanagari,"english");
    li.append(a);
  }else{
    const span=document.createElement("span");
    span.textContent=label;
    span.setAttribute("aria-current","page");
    const devanagari=devanagariFor(label);
    if(devanagari)stackLabel(span,label,devanagari,"english");
    li.append(span);
  }
  parent.append(li);
}
function makeReaderThemeToggle(){
  const readerThemeToggle=document.createElement("button");
  readerThemeToggle.className="vd-reader-theme-toggle";
  readerThemeToggle.type="button";
  readerThemeToggle.setAttribute("data-theme-toggle","");
  readerThemeToggle.setAttribute("aria-label","Toggle dark mode");
  readerThemeToggle.innerHTML='<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><circle cx="8" cy="8" r="6.25" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.75a6.25 6.25 0 0 1 0 12.5z" fill="currentColor"/></svg>';
  let savedReaderTheme=null;
  try{savedReaderTheme=localStorage.getItem("theme")}catch(e){}
  if(savedReaderTheme==="light"||savedReaderTheme==="dark")document.documentElement.dataset.theme=savedReaderTheme;
  else document.documentElement.removeAttribute("data-theme");
  const readerDarkQuery=window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)"):null;
  const readerTheme=()=>document.documentElement.dataset.theme||(readerDarkQuery&&readerDarkQuery.matches?"dark":"light");
  const syncReaderTheme=()=>{
    const dark=readerTheme()==="dark";
    readerThemeToggle.setAttribute("aria-pressed",String(dark));
    readerThemeToggle.title=dark?"Switch to light mode":"Switch to dark mode";
  };
  readerThemeToggle.addEventListener("click",()=>{
    const next=readerTheme()==="dark"?"light":"dark";
    document.documentElement.dataset.theme=next;
    try{localStorage.setItem("theme",next)}catch(e){}
    syncReaderTheme();
  });
  if(readerDarkQuery&&readerDarkQuery.addEventListener)readerDarkQuery.addEventListener("change",syncReaderTheme);
  syncReaderTheme();
  return readerThemeToggle;
}
function installReaderSearch(header){
  if(!header||document.body.classList.contains("home-page"))return;
  const form=header.querySelector('form.vd-search-form,form.site-search,form[role="search"],.site-search form');
  if(!form||header.querySelector(".vd-reader-search-open"))return;
  form.classList.add("vd-reader-search-form");
  if(!form.id)form.id="vd-reader-search-form";
  const input=form.querySelector('input[type="search"],input[name="q"]');
  const trigger=document.createElement("button");
  trigger.className="vd-reader-search-open";
  trigger.type="button";
  trigger.setAttribute("aria-label","Search");
  trigger.setAttribute("aria-expanded","false");
  trigger.setAttribute("aria-controls",form.id);
  const label=document.createElement("span");
  label.textContent="Search";
  const shortcut=document.createElement("kbd");
  shortcut.textContent=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent||"")?"⌘K":"Ctrl K";
  trigger.append(label,shortcut);
  form.parentNode.insertBefore(trigger,form);
  const open=()=>{
    form.classList.add("is-open");
    trigger.setAttribute("aria-expanded","true");
    input?.focus();
  };
  const close=()=>{
    form.classList.remove("is-open");
    trigger.setAttribute("aria-expanded","false");
    trigger.focus();
  };
  trigger.addEventListener("click",()=>form.classList.contains("is-open")?close():open());
  input?.addEventListener("keydown",event=>{
    if(event.key==="Escape"&&form.classList.contains("is-open")){
      event.preventDefault();
      close();
    }
  });
  if(!document.body.dataset.vdReaderSearchShortcut){
    document.body.dataset.vdReaderSearchShortcut="true";
    document.addEventListener("keydown",event=>{
      if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==="k"){
        const current=document.querySelector("header.vd-global-header .vd-reader-search-open");
        if(current){event.preventDefault();current.click()}
      }
    });
  }
}
function ensureReaderBrand(header){
  if(!header||document.body.classList.contains("home-page"))return;
  const brand=header.querySelector(".brand");
  if(!brand)return;
  if(brand.querySelector('[lang$="-Deva"]')&&!/[A-Za-z]/.test(brand.textContent||"")&&!brand.querySelector(".vd-reader-brand-label")){
    const label=document.createElement("span");
    label.className="vd-reader-brand-label";
    label.lang="en";
    label.textContent="Vivekadrishti";
    brand.append(label);
    if(!brand.hasAttribute("aria-label"))brand.setAttribute("aria-label","Vivekadrishti home");
  }
}
function makeHeader(path){
  const header=document.createElement("header");
  header.className="site-header vd-global-header";
  const row=document.createElement("div");
  row.className="vd-nav-wrap";
  const brand=document.createElement("a");
  brand.className="brand";
  brand.href=SITE;
  brand.textContent="Vivekadrishti";
  brand.lang="en";
  const toggle=document.createElement("button");
  toggle.className="vd-menu-toggle";
  toggle.type="button";
  toggle.setAttribute("aria-expanded","false");
  toggle.setAttribute("aria-controls","vd-primary-nav");
  toggle.setAttribute("aria-label","Open navigation");
  toggle.innerHTML='<span></span><span></span><span></span>';
  const nav=document.createElement("nav");
  nav.className="site-nav vd-primary-nav";
  nav.id="vd-primary-nav";
  nav.setAttribute("aria-label","Primary navigation");
  const links=[
    [SITE,"Home",path==="/advaita"],
    [SITE+"#documents","Defending Dharma",/\/articles\/(?:a-vaishnava-lens-on-vishnu-as-the-supreme-deity|a-shaiva-lens-on-shiva-as-the-supreme-deity|meat-eating-in-hinduism-through-the-lens-of-shastra|a-case-for-the-scriptural-validity-of-the-agamas|hinduism-on-women|varna-vicara|a-shashtric-lens-of-varna-part-one)(?:\/|$)/.test(path)],
    [SITE+"books/adi-shankaracharya/","Advaita texts",/\/books\//.test(path)],
    [SITE+"pages/purana-library/","Puranas",/purana|bhagavatam|vishnu-purana/i.test(path)],
    [SITE+"pages/indology/","Indology",/indology|aryan-migration|steppe-ancestry/i.test(path)],
  ];
  links.forEach(([href,label,current])=>{
    const a=document.createElement("a");
    a.href=href;
    a.textContent=label;
    if(current)a.setAttribute("aria-current","page");
    const devanagari=devanagariFor(label);
    if(devanagari)stackLabel(a,label,devanagari,"english");
    nav.append(a);
  });
  const back=document.createElement("a");
  back.className="vd-back-link";
  back.href=SITE;
  let previousPage="";
  try{
    const referrer=new URL(document.referrer);
    if(referrer.origin===location.origin&&referrer.href!==location.href)previousPage=referrer.href;
  }catch{}
  if(previousPage)back.href=previousPage;
  back.title=previousPage?"Go to the previous page":"Return to the home page";
  back.setAttribute("aria-label",previousPage?"Go to the previous page":"Go to the home page");
  back.textContent="Back";
  stackLabel(back,"Back",devanagariFor("Back"),false);
  if(path!=="/advaita"&&path!=="/")nav.append(back);
  const form=document.createElement("form");
  form.className="vd-search-form";
  form.action=SITE+"search/";
  form.method="get";
  form.setAttribute("role","search");
  const label=document.createElement("label");
  label.className="vd-visually-hidden";
  label.htmlFor="vd-site-search";
  label.textContent="Search Viveka Dṛṣṭi";
  const input=document.createElement("input");
  input.type="search";
  input.id="vd-site-search";
  input.name="q";
  input.placeholder="Search";
  input.required=true;
  input.autocomplete="off";
  const button=document.createElement("button");
  button.type="submit";
  button.textContent="Search";
  stackLabel(button,"Search","अन्वेषणम्");
  form.append(label,input,button);
  if(document.body.classList.contains("home-page")){
    form.classList.add("hp-library-search");
    form.id="hp-library-search";
    button.replaceChildren(document.createTextNode("Search"));
    const searchOpen=document.createElement("button");
    searchOpen.className="hp-library-search-open";
    searchOpen.type="button";
    searchOpen.setAttribute("aria-label","Search");
    searchOpen.setAttribute("aria-expanded","false");
    searchOpen.setAttribute("aria-controls","hp-library-search");
    const searchLabel=document.createElement("span");
    searchLabel.textContent="Search";
    const searchShortcut=document.createElement("kbd");
    searchShortcut.textContent=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent||"")?"⌘K":"Ctrl K";
    searchOpen.append(searchLabel,searchShortcut);
    form.append(searchOpen);
    const openHomeSearch=()=>{
      form.classList.add("is-open");
      searchOpen.setAttribute("aria-expanded","true");
      input.focus();
    };
    const closeHomeSearch=()=>{
      form.classList.remove("is-open");
      searchOpen.setAttribute("aria-expanded","false");
      searchOpen.focus();
    };
    searchOpen.addEventListener("click",openHomeSearch);
    input.addEventListener("keydown",event=>{
      if(event.key==="Escape"){
        event.preventDefault();
        closeHomeSearch();
      }
    });
    document.addEventListener("keydown",event=>{
      if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==="k"){
        event.preventDefault();
        if(form.classList.contains("is-open"))input.focus();
        else openHomeSearch();
      }
    });

    const themeButton=document.createElement("button");
    themeButton.className="hp-library-theme-toggle";
    themeButton.type="button";
    themeButton.setAttribute("data-theme-toggle","");
    themeButton.setAttribute("aria-label","Toggle dark mode");
    themeButton.innerHTML='<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><circle cx="8" cy="8" r="6.25" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.75a6.25 6.25 0 0 1 0 12.5z" fill="currentColor"/></svg>';
    const homeDarkQuery=window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)"):null;
    const homeTheme=()=>document.documentElement.dataset.theme||(homeDarkQuery&&homeDarkQuery.matches?"dark":"light");
    const syncHomeTheme=()=>{
      const dark=homeTheme()==="dark";
      themeButton.setAttribute("aria-pressed",String(dark));
      themeButton.title=dark?"Switch to light mode":"Switch to dark mode";
    };
    themeButton.addEventListener("click",()=>{
      const next=homeTheme()==="dark"?"light":"dark";
      document.documentElement.dataset.theme=next;
      try{localStorage.setItem("theme",next)}catch(e){}
      syncHomeTheme();
    });
    if(homeDarkQuery&&homeDarkQuery.addEventListener)homeDarkQuery.addEventListener("change",syncHomeTheme);
    syncHomeTheme();
    row.append(brand,toggle,nav,form,themeButton);
  }else{
    row.append(brand,toggle,nav,form,makeReaderThemeToggle());
  }
  header.append(row);
  if(!document.body.classList.contains("home-page"))installReaderSearch(header);
  const crumbs=document.body.classList.contains("home-page")?[]:makeCrumbs(path);
  if(crumbs.length){
    const crumbRow=document.createElement("div");
    crumbRow.className="vd-breadcrumb-row";
    const crumbNav=document.createElement("nav");
    crumbNav.className="vd-breadcrumb-inner";
    crumbNav.setAttribute("aria-label","Breadcrumb");
    const list=document.createElement("ol");
    crumbs.forEach((item,index)=>addLink(list,item.href,item.label,index===crumbs.length-1));
    crumbNav.append(list);
    crumbRow.append(crumbNav);
    header.append(crumbRow);
  }
  form.addEventListener("submit",event=>{
    const term=input.value.trim();
    if(!term){event.preventDefault();input.focus();return;}
    input.value=term;
  });
  toggle.addEventListener("click",()=>{
    const open=nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded",String(open));
    toggle.setAttribute("aria-label",open?"Close navigation":"Open navigation");
  });
  nav.addEventListener("click",event=>{
    if(event.target.closest("a")){
      nav.classList.remove("open");
      toggle.setAttribute("aria-expanded","false");
      toggle.setAttribute("aria-label","Open navigation");
    }
  });
  return header;
}
function fixInlineLabelSpacing(){
  document.querySelectorAll("main.site-main .article-body :is(p,li,td,dd,dt,div)>strong,main.site-main .article-body :is(p,li,td,dd,dt,div)>b").forEach(label=>{
    const next=label.nextSibling;
    if(!next||next.nodeType!==3)return;
    const text=next.textContent||"";
    if(text&&!/^\s/.test(text)&&! /^[,.;:!?)}\]]/.test(text))next.textContent=" "+text;
  });
}
function watchSearchResults(){
  const results=document.querySelector(".search-results");
  if(!results||results.dataset.vdLabelWatch==="true")return;
  results.dataset.vdLabelWatch="true";
  const observer=new MutationObserver(()=>applyPageLabels(results));
  observer.observe(results,{childList:true,subtree:true});
}
function watchDynamicLabels(){
  const root=document.querySelector("main.site-main")||document.body;
  if(root.dataset.vdLabelWatch==="true")return;
  root.dataset.vdLabelWatch="true";
  const observer=new MutationObserver(records=>{
    const changed=new Set(records.map(record=>record.target).filter(node=>node&&node.nodeType===1));
    changed.forEach(node=>applyPageLabels(node));
    if(records.some(record=>Array.from(record.addedNodes).some(node=>node&&node.nodeType===1)))enhancePuranaChapterLabels(root);
  });
  observer.observe(root,{childList:true,subtree:true});
}

function enhancePuranaChapterLabels(root=document){
  const pagePath=normalizedPath().toLowerCase();
  if(!/purana|bhagavatam/.test(pagePath))return;
  const scope=root&&root.querySelectorAll?root:document;
  const selector=".chapter-list a,.chapter-grid a,.context-chapter-list a";
  const links=Array.from(scope.querySelectorAll(selector));
  if(!links.length)return;

  const clean=value=>String(value||"").replace(/\s+/g," ").trim();
  const nameFrom=value=>{
    const text=clean(value);
    const match=text.match(/^(?:(?:chapter\s+)?\d+(?:\.\d+)*)(?:\s*[—–-]\s*|\s*:\s*)(.+)$/i);
    return match?clean(match[1]):"";
  };
  const referenceFor=link=>{
    const label=clean(link.textContent);
    let route="";
    try{
      const url=new URL(link.getAttribute("href")||"",location.href);
      route=(url.pathname+url.hash).toLowerCase();
    }catch(_error){}
    let match=route.match(/\/vishnu-purana-book-(\d+)-chapter-(\d+)/i);
    if(match)return String(Number(match[1]))+"."+String(Number(match[2]));
    match=route.match(/\/(?:srimad-)?bhagavatam-canto-(\d+)[^#]*#chapter-(\d+)/i);
    if(match)return String(Number(match[1]))+"."+String(Number(match[2]));
    match=route.match(/\/bhavishya-purana-(?:pratisargaparvan|madhyamaparvan)-part-(\d+)-chapter-(\d+)/i);
    if(match)return String(Number(match[1]))+"."+String(Number(match[2]));
    match=route.match(/\/bhavishya-purana-(?:brahmaparvan|uttaraparvan)-chapter-(\d+)/i);
    if(match)return "1."+String(Number(match[1]));
    match=route.match(/\/[^/]*(?:purana|bhagavatam)-book-(\d+)-chapter-(\d+)/i);
    if(match)return String(Number(match[1]))+"."+String(Number(match[2]));
    match=label.match(/^(\d+(?:\.\d+)+)(?:\s|$)/);
    if(match)return match[1];
    match=route.match(/(?:#chapter-|(?:^|[-/])chapter-)(\d+)/i);
    if(match)return "1."+String(Number(match[1]));
    return "";
  };

  for(const link of links){
    if(link.dataset.vdPuranaChapterLabel==="true")continue;
    const label=clean(link.textContent);
    const reference=referenceFor(link);
    if(!reference)continue;
    const searchTitle=clean(link.getAttribute("data-search-title"));
    const chapterName=nameFrom(label)||nameFrom(searchTitle)||
      (searchTitle&&!/^(?:chapter\s+)?\d+(?:\.\d+)*$/i.test(searchTitle)?searchTitle:"");
    const referenceNode=document.createElement("span");
    referenceNode.className="purana-chapter-reference";
    referenceNode.textContent=reference;
    link.replaceChildren(referenceNode);
    if(chapterName){
      const nameNode=document.createElement("span");
      nameNode.className="purana-chapter-name";
      nameNode.textContent=chapterName;
      nameNode.hidden=!document.body.classList.contains("purana-chapter-names-visible");
      link.appendChild(nameNode);
    }
    link.dataset.vdPuranaChapterLabel="true";
  }

  const hasNames=!!document.querySelector(".purana-chapter-name");
  if(!hasNames||document.querySelector(".purana-chapter-name-tools"))return;
  const tools=document.createElement("div");
  tools.className="purana-chapter-name-tools";
  const input=document.createElement("input");
  input.type="checkbox";
  input.id="purana-chapter-name-toggle";
  input.className="purana-chapter-name-toggle";
  const showing=document.body.classList.contains("purana-chapter-names-visible");
  input.checked=showing;
  input.setAttribute("aria-label","Chapter names");
  input.addEventListener("change",()=>{
    const next=input.checked;
    document.body.classList.toggle("purana-chapter-names-visible",next);
    document.querySelectorAll(".purana-chapter-name").forEach(node=>{node.hidden=!next});
  });
  const label=document.createElement("label");
  label.htmlFor=input.id;
  label.textContent="Chapter names";
  tools.append(input,label);
  const reader=document.querySelector(".reader");
  const firstList=document.querySelector(selector);
  if(reader&&reader.parentNode)reader.parentNode.insertBefore(tools,reader);
  else if(firstList&&firstList.parentNode)firstList.parentNode.insertBefore(tools,firstList);
}

function repairMmkLayout(path){
  if(!/\/articles\/mulamadhyamakakarika-with-chandrakirti(?:\/|$)/i.test(path))return;
  document.body.classList.remove("vp-book-1");
  document.querySelectorAll('link[rel~="stylesheet"][href*="vishnu-purana-chapter-reader.css"]').forEach(link=>link.remove());
}
function cleanMaskPlaceholders(root){
  if(!root)return;
  const clean=node=>{
    const cleaned=(node.nodeValue||'').replace(/_+MASK_+/gi,'');
    if(cleaned.trim())node.nodeValue=cleaned;
    else node.parentNode?.removeChild(node);
  };
  if(root.nodeType===Node.TEXT_NODE){
    if(/_+MASK_+/i.test(root.nodeValue||''))clean(root);
    return;
  }
  if(!document.createTreeWalker)return;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  const nodes=[];
  while(walker.nextNode()){
    if(/_+MASK_+/i.test(walker.currentNode.nodeValue||''))nodes.push(walker.currentNode);
  }
  nodes.forEach(clean);
}
function initializePrimaryShastraContents(){
 if(!document.body?.classList.contains("primary-shastra-index-page"))return;
 if(!window.matchMedia("(max-width:700px)").matches)return;
 document.querySelectorAll("details.contents-disclosure[open]").forEach(menu=>{menu.open=false;});
}
const gitaChapterLabels=[
 "Arjuna-viṣāda-yoga","Sāṃkhya-yoga","Karma-yoga","Jñāna-karma-saṃnyāsa-yoga",
 "Karma-saṃnyāsa-yoga","Dhyāna-yoga","Jñāna-vijñāna-yoga","Akṣara-brahma-yoga",
 "Rāja-vidyā-rāja-guhya-yoga","Vibhūti-yoga","Viśvarūpa-darśana-yoga","Bhakti-yoga",
 "Kṣetra-kṣetrajña-vibhāga-yoga","Guṇa-traya-vibhāga-yoga","Puruṣottama-yoga",
 "Daivāsura-sampad-vibhāga-yoga","Śraddhā-traya-vibhāga-yoga","Mokṣa-saṃnyāsa-yoga"
];
const gitaChapterSubtitles=[
 "First Discourse: The Despondency of Arjuna","Second Discourse: Sankhya-Yoga",
 "Third Discourse: Karma-Yoga","Fourth Discourse: Jnana-Yoga","Fifth Discourse: Samnyasa-Yoga",
 "Sixth Discourse: Dhyana-Yoga","Seventh Discourse: Vijnana-Yoga","Eighth Discourse: Abhyasa-Yoga",
 "Ninth Discourse: Sovereign Wisdom and Secret","Tenth Discourse: Divine Manifestations",
 "Eleventh Discourse: The Universal Form","Twelfth Discourse: Bhakti-Yoga",
 "Thirteenth Discourse: Matter and Spirit","Fourteenth Discourse: The Three Gunas",
 "Fifteenth Discourse: The Supreme Spirit","Sixteenth Discourse: Spirituality and Materialism",
 "Seventeenth Discourse: The Threefold Faith","Eighteenth Discourse: Conclusion"
];
function normalizeGitaChapterHeading(){
 if(!document.body?.classList.contains("gita-page")||document.body.classList.contains("bhagavatam-page"))return;
 const hero=document.querySelector(".gita-hero"),heading=hero?.querySelector("h1");
 if(!heading)return;
 const explicit=Number(document.querySelector("[data-gita-chapter]")?.dataset.gitaChapter);
 const match=heading.textContent.trim().match(/^(\d+)\s*\./);
 const chapter=explicit||(match?Number(match[1]):0);
 if(!chapter||!gitaChapterLabels[chapter-1])return;
 heading.textContent=chapter+". "+gitaChapterLabels[chapter-1];
 hero.querySelector(".eyebrow")?.remove();
 hero.querySelector(".gita-rule")?.remove();
 let subtitle=hero.querySelector(".subtitle");
 if(!subtitle){subtitle=document.createElement("p");subtitle.className="subtitle";heading.after(subtitle)}
 subtitle.textContent=gitaChapterSubtitles[chapter-1];
}
let docsTocState=null;
function docsTocSource(){
  if(!document.body||document.body.classList.contains("home-page")||document.body.id==="home-directory")return null;
  const selectors=[".gita-reader-toc",".side-toc .toc",".side-toc #desktop-toc","#desktop-toc","#canto-nav",".gita-contents",".mmk-reader-toc","#reader-toc","main article nav.toc","main article .toc"];
  for(const selector of selectors){
    const node=document.querySelector(selector);
    if(!node||node.closest(".vd-docs-toc-float"))continue;
    if(node.querySelector(".reader-jump-form,#reader-jump-input"))continue;
    return node;
  }
  return null;
}
function docsTocMain(){
  return document.querySelector("main.site-main")||document.querySelector("main")||document.querySelector("article");
}
function constrainReaderMain(){
  if(!document.body||document.body.classList.contains("home-page")||document.body.id==="home-directory")return false;
  const body=document.body;
  const main=document.querySelector("main.site-main")||document.querySelector("main");
  if(!main)return false;
  if(body.classList.contains("bhagavatam-page")&&body.querySelector("[data-bhagavatam-reader]")){
    body.style.setProperty("display","block","important");
    body.style.setProperty("box-sizing","border-box","important");
    body.style.setProperty("width","100%","important");
    body.style.setProperty("max-width","64rem","important");
    body.style.setProperty("min-width","0","important");
    body.style.setProperty("margin","0 auto","important");
    body.style.setProperty("padding","0 1.25rem 2.5rem","important");
    main.style.setProperty("box-sizing","border-box","important");
    main.style.setProperty("width","100%","important");
    main.style.setProperty("max-width","none","important");
    main.style.setProperty("min-width","0","important");
    main.style.setProperty("margin","0","important");
    main.style.setProperty("padding","0","important");
    const article=main.querySelector(":scope > article.hp-home, :scope > article.article-shell");
    if(article){
      article.style.setProperty("box-sizing","border-box","important");
      article.style.setProperty("width","100%","important");
      article.style.setProperty("max-width","none","important");
      article.style.setProperty("min-width","0","important");
      article.style.setProperty("margin","0","important");
      article.style.setProperty("padding","0","important");
    }
    return true;
  }
  if(body.classList.contains("fh-bhagavatam-firehymn-demo")){
    body.style.setProperty("display","block","important");
    body.style.setProperty("box-sizing","border-box","important");
    body.style.setProperty("width","100%","important");
    body.style.setProperty("max-width","none","important");
    body.style.setProperty("min-width","0","important");
    body.style.setProperty("min-height","100vh","important");
    body.style.setProperty("margin","0","important");
    body.style.setProperty("padding","0","important");
    const setFirehymnReaderWidth=()=>{
      const compact=window.matchMedia("(max-width: 760px)").matches;
      main.style.setProperty("box-sizing","border-box","important");
      main.style.setProperty("width",compact?"calc(100% - 2rem)":"calc(100% - 20rem)","important");
      main.style.setProperty("max-width","none","important");
      main.style.setProperty("min-width","0","important");
      main.style.setProperty("padding","0","important");
      main.style.setProperty("margin-left",compact?"1rem":"18rem","important");
      main.style.setProperty("margin-right",compact?"1rem":"2rem","important");
    };
    setFirehymnReaderWidth();
    if(!main.dataset.fhFirehymnLayout){
      window.addEventListener("resize",setFirehymnReaderWidth,{passive:true});
      main.dataset.fhFirehymnLayout="true";
    }
    return true;
  }
  const wideScripture=body.matches("body.gita-page, body.article-standard-page.advaita-standard-reader")
    ||!!body.querySelector(".bp-reader,.mmk-content,.sutra-unit,.sb-chapter-shell");
  body.style.setProperty("display","block","important");
  body.style.setProperty("box-sizing","border-box","important");
  body.style.setProperty("width","100%","important");
  body.style.setProperty("max-width",wideScripture?"none":"64rem","important");
  body.style.setProperty("min-width","0","important");
  body.style.setProperty("margin","0 auto","important");
  body.style.setProperty("padding","0 1.25rem 2.5rem","important");
  main.style.setProperty("box-sizing","border-box","important");
  main.style.setProperty("width",wideScripture?"100%":"calc(100% + 2.5rem)","important");
  main.style.setProperty("max-width",wideScripture?"min(1320px, max(960px, calc(100vw - 360px)))":"64rem","important");
  main.style.setProperty("min-width","0","important");
  main.style.setProperty("padding-left","1.25rem","important");
  main.style.setProperty("padding-right","1.25rem","important");
  main.style.setProperty("margin-left",wideScripture?"auto":"-1.25rem","important");
  main.style.setProperty("margin-right",wideScripture?"auto":"-1.25rem","important");
  return true;
}
function docsTocLinks(root){return root?[...root.querySelectorAll("a[href]")]:[]}
function docsTocAnchorTarget(link){
  try{
    const url=new URL(link.getAttribute("href")||"",location.href),current=new URL(location.href);
    if(url.origin!==current.origin||url.pathname.replace(/\/+$/,"")!==current.pathname.replace(/\/+$/,"")||url.search!==current.search||!url.hash)return null;
    let id="";
    try{id=decodeURIComponent(url.hash.slice(1))}catch(_error){id=url.hash.slice(1)}
    return document.getElementById(id);
  }catch(_error){return null}
}
function docsTocIsAnchorRail(links){
  if(!links.length)return false;
  return links.every(link=>{
    try{
      const url=new URL(link.getAttribute("href")||"",location.href),current=new URL(location.href);
      return url.origin===current.origin
        &&url.pathname.replace(/\/+$/,"")===current.pathname.replace(/\/+$/,"")
        &&url.search===current.search&&!!url.hash;
    }catch(_error){return false}
  });
}
function docsTocRemoveIds(root){
  if(root.nodeType===Node.ELEMENT_NODE)root.removeAttribute("id");
  root.querySelectorAll("[id]").forEach(node=>node.removeAttribute("id"));
}
function docsTocCurrentPath(){
  try{return new URL(location.href).pathname.replace(/\/+$/,"")||"/"}catch(_error){return location.pathname}
}
function docsTocMarkCurrentRoute(root){
  const currentPath=docsTocCurrentPath(),links=docsTocLinks(root);
  let current=links.find(link=>link.getAttribute("aria-current")==="page");
  if(!current)current=links.find(link=>{
    try{
      const url=new URL(link.getAttribute("href")||"",location.href);
      return url.origin===location.origin&&(url.pathname.replace(/\/+$/,"")||"/")===currentPath&&!url.hash;
    }catch(_error){return false}
  });
  links.forEach(link=>{
    if(link===current)link.setAttribute("aria-current","page");
    else if(link.getAttribute("aria-current")==="page")link.removeAttribute("aria-current");
  });
}
function docsTocBuildFloat(source){
  const float=document.createElement("nav");
  float.className="vd-docs-toc-float";
  float.dataset.vdDocsToc="true";
  float.setAttribute("aria-label",source.getAttribute("aria-label")||"Contents");
  const title=document.createElement("div");
  title.className="vd-docs-toc-title";
  const titleSelector=".gita-reader-toc-title,.toc-title,.side-toc-title,h2";
  const sourceTitle=source.matches(titleSelector)?source:source.querySelector(titleSelector);
  title.textContent=sourceTitle?.textContent.replace(/\s+/g," ").trim()||"Contents";
  const contents=source.cloneNode(true);
  const clonedTitle=contents.matches(titleSelector)?contents:contents.querySelector(titleSelector);
  clonedTitle?.remove();
  docsTocRemoveIds(contents);
  contents.removeAttribute("aria-label");
  float.append(title,contents);
  return float;
}
function docsTocSetActive(state){
  if(!state.anchorMode)return;
  const links=docsTocLinks(state.float);
  let active=null;
  for(const link of links){
    const target=docsTocAnchorTarget(link);
    if(target&&target.getBoundingClientRect().top<=90)active=link;
  }
  if(!active)active=links[0]||null;
  links.forEach(link=>{
    if(link===active)link.setAttribute("aria-current","location");
    else if(link.getAttribute("aria-current")==="location")link.removeAttribute("aria-current");
  });
  if(active){
    const rail=state.float.getBoundingClientRect(),item=active.getBoundingClientRect();
    if(item.top<rail.top+6||item.bottom>rail.bottom-6)active.scrollIntoView({block:"nearest"});
  }
}
function docsTocDispose(state){
  if(!state)return;
  window.removeEventListener("scroll",state.schedule);
  window.removeEventListener("resize",state.schedule);
  if(state.frame)window.cancelAnimationFrame(state.frame);
  state.float?.remove();
  docsTocRestoreSource(state);
}
function docsTocRestoreSource(state){
  const node=state?.sourceContainer;
  if(!node)return;
  node.classList.remove("vd-docs-toc-source-hidden");
  if(state.sourceDisplayValue)node.style.setProperty("display",state.sourceDisplayValue,state.sourceDisplayPriority||"");
  else node.style.removeProperty("display");
  node.removeAttribute("aria-hidden");
  node.inert=false;
}
function docsTocSetSourceHidden(state,hidden){
  const node=state.sourceContainer;
  node.classList.toggle("vd-docs-toc-source-hidden",hidden);
  if(hidden)node.style.setProperty("display","none","important");
  else if(state.sourceDisplayValue&&state.sourceDisplayValue!=="none")node.style.setProperty("display",state.sourceDisplayValue,state.sourceDisplayPriority||"");
  else node.style.setProperty("display","block","important");
  node.setAttribute("aria-hidden",String(hidden));
  node.inert=hidden;
}
function docsTocUpdate(state){
  if(!state||!state.source.isConnected||!state.main.isConnected){
    docsTocDispose(state);
    if(docsTocState===state)docsTocState=null;
    return;
  }
  const mainRect=state.main.getBoundingClientRect();
  const contentLeft=mainRect.left+(parseFloat(getComputedStyle(state.main).paddingLeft)||0);
  const leftRoom=contentLeft-24,width=Math.min(280,leftRoom);
  const visible=width>=140;
  state.float.style.width=(visible?width:Math.max(140,width))+"px";
  state.float.style.left=Math.max(0,contentLeft-(visible?width:140)-24)+"px";
  state.float.style.setProperty("display",visible?"block":"none","important");
  state.float.style.setProperty("opacity",visible?"1":"0","important");
  state.float.style.setProperty("visibility",visible?"visible":"hidden","important");
  state.float.style.setProperty("pointer-events",visible?"auto":"none","important");
  state.float.classList.toggle("shown",visible);
  state.float.setAttribute("aria-hidden",String(!visible));
  state.float.inert=!visible;
  docsTocSetSourceHidden(state,visible);
  if(visible)docsTocSetActive(state);
}
function initDocsToc(){
  normalizeGitaChapterHeading();
  if(document.body?.classList.contains("home-page")||document.body?.id==="home-directory"){
    if(docsTocState)docsTocDispose(docsTocState);
    docsTocState=null;
    return false;
  }
  const source=docsTocSource(),main=docsTocMain();
  if(!source||!main){
    if(docsTocState)docsTocDispose(docsTocState);
    docsTocState=null;
    return false;
  }
  const markup=source.outerHTML;
  if(docsTocState&&docsTocState.source===source&&docsTocState.float.isConnected){
    if(docsTocState.markup!==markup){
      docsTocDispose(docsTocState);
      docsTocState=null;
    }else{
      docsTocUpdate(docsTocState);
      return true;
    }
  }
  if(docsTocState)docsTocDispose(docsTocState);
  const float=docsTocBuildFloat(source),links=docsTocLinks(float),anchorMode=docsTocIsAnchorRail(links);
  if(!anchorMode)docsTocMarkCurrentRoute(float);
  document.body.append(float);
  const sourceContainer=source.closest(".side-toc")||source;
  const state={source,sourceContainer,sourceDisplayValue:sourceContainer.style.getPropertyValue("display"),sourceDisplayPriority:sourceContainer.style.getPropertyPriority("display"),main,float,anchorMode,markup,frame:0};
  const schedule=()=>{
    if(state.frame)return;
    state.frame=window.requestAnimationFrame(()=>{state.frame=0;docsTocUpdate(state)});
  };
  state.schedule=schedule;
  window.addEventListener("scroll",schedule,{passive:true});
  window.addEventListener("resize",schedule,{passive:true});
  docsTocState=state;
  docsTocUpdate(state);
  return true;
}
window.VDInitDocsToc=initDocsToc;

function mount(){
  if(!document.head||!document.body)return false;
  cleanMaskPlaceholders(document.body);
  repairMmkLayout(normalizedPath());
  bindReaderDisclosureState();
  addFavicon();
  addFonts();
  addStyles();
  placeDocsDesignLast();
  document.body.classList.add("vd-chrome-page");
  constrainReaderMain();
  initializePrimaryShastraContents();
  const homePage=document.body.classList.contains("home-page");
  let header=document.querySelector("body > header.vd-global-header");
  if(header&&!header.classList.contains("site-header"))header.classList.add("site-header");
  document.querySelectorAll("body > header.site-header, body > header.sitebar, body > header.topbar, body > header.ad-topbar").forEach(node=>{
    if(node!==header)node.remove();
  });
  if(!header){
    header=makeHeader(normalizedPath());
    document.body.prepend(header);
  }else if(!homePage&&!header.querySelector(".vd-reader-theme-toggle")){
    const row=header.querySelector(".vd-nav-wrap")||header;
    row.append(makeReaderThemeToggle());
  }
  if(!homePage){
    ensureReaderBrand(header);
    installReaderSearch(header);
  }
  applyPageLabels();
  normalizeScriptureIndexLabels();
  enhancePuranaChapterLabels();
  const footer=document.querySelector(".site-footer");
  if(footer)applyPageLabels(footer);
  fixInlineLabelSpacing();
  watchSearchResults();
  watchDynamicLabels();
  initDocsToc();
  return true;
}
function normalizeScriptureIndexLabels(){
 if(!document.body.classList.contains("scripture-index-page"))return;
 const partLabels={
  "Prathamāṃśaḥ":"Part 1","Dvitīyāṃśaḥ":"Part 2","Tṛtīyāṃśaḥ":"Part 3",
  "Caturthāṃśaḥ":"Part 4","Pañcamāṃśaḥ":"Part 5","Ṣaṣṭhāṃśaḥ":"Part 6"
 };
 document.querySelectorAll("main .catalog-dev").forEach(node=>node.remove());
 document.querySelectorAll("main .catalog-iast").forEach(node=>{
  const label=node.textContent.replace(/\s+/g," ").trim();
  const canto=label.match(/^Skandha\s+(\d+)$/i);
  if(canto)node.textContent="Canto "+canto[1];
  else if(partLabels[label])node.textContent=partLabels[label];
  node.style.setProperty("font-style","normal","important");
  node.dataset.vdIndexLabel="true";
 });
}
function init(){
  if(!mount()||window.__vivekaSiteChromeObserver)return;
  const observer=new MutationObserver(records=>{
    records.forEach(record=>record.addedNodes.forEach(node=>cleanMaskPlaceholders(node)));
    normalizeScriptureIndexLabels();
    if(!document.querySelector("body > header.vd-global-header"))mount();
    else initDocsToc();
  });
  observer.observe(document.body,{childList:true,subtree:true});
  window.__vivekaSiteChromeObserver=observer;
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});
else init();
})();

