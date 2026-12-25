# आवाज़, म्यूज़िक और साउंड कहाँ से लें

## हिंदी AI आवाज़

| कहाँ से | कीमत | ध्यान दें |
| --- | --- | --- |
| **edge-tts** (Microsoft की आवाज़ें) | मुफ़्त, key नहीं चाहिए | ज़्यादातर कैरेक्टर इसी से बने |
| **Sarvam AI** (sarvam.ai) | अपनी API key चाहिए | सूत्रधार की अच्छी हिंदी आवाज़ के लिए आज़माया |

edge-tts में हिंदी की 2 आवाज़ें हैं: `hi-IN-MadhurNeural` (आदमी) और `hi-IN-SwaraNeural` (औरत)। अलग कैरेक्टर के लिए pitch और rate बदलते हैं:

| कैरेक्टर | आवाज़ | rate | pitch |
| --- | --- | --- | --- |
| सूत्रधार | Swara | -10% | -5Hz |
| छोटा लड़का | Madhur | +14% | +28Hz |
| बड़ा लड़का | Madhur | +2% | +7Hz |
| भारी आवाज़ वाला आदमी | Madhur | -4% | -8Hz |
| दादी | Swara | -18% | -15Hz |

- "Multilingual" या अंग्रेज़ी आवाज़ से हिंदी मत बुलवाइए, उच्चारण गलत आता है।
- "हा हा हा" मत लिखिए, AI गलत पढ़ता है। "अरे बाप रे!" जैसा लिखिए।
- हर क्लिप को `transcribe.py` से वापस टेक्स्ट बनाकर जाँचिए कि सही बोला या नहीं।
- edge-tts एक अनौपचारिक मुफ़्त टूल है। कमाई वाले वीडियो से पहले Microsoft की शर्तें देख लें।

## म्यूज़िक और साउंड इफ़ेक्ट

`tools/audio_search.py` **Openverse** (openverse.org) पर ढूँढता है। खाता या key नहीं चाहिए।

- म्यूज़िक **Jamendo** और Wikimedia Commons से आता है।
- साउंड इफ़ेक्ट **Freesound** से आते हैं।
- टूल सिर्फ़ CC0, public domain और CC BY दिखाता है। इनसे कमाई वाला वीडियो बना सकते हैं।
- **CC BY** में बनाने वाले का नाम वीडियो के विवरण में लिखना ज़रूरी है। `publish_pack.py` यह क्रेडिट खुद निकालता है।

```powershell
& $py "tools\audio_search.py" search music "indian flute"
& $py "tools\audio_search.py" search sfx "whoosh" --max-seconds 3
```

अच्छे खोज शब्द: whoosh, magic sparkle, comedy boing, gasp, laugh crowd, crowd ambience, crickets night, birds, sizzle frying, footsteps dirt।

और जगहें: YouTube Studio की Audio Library, Pixabay Music। दोनों मुफ़्त हैं, पर हर ट्रैक की शर्त देख लें।

## स्टॉक वीडियो

`tools/broll_search.py`: Wikimedia Commons (key नहीं चाहिए) और Pexels (मुफ़्त key चाहिए, `tools\.keys\pexels.txt` में रखें)।

## आवाज़ का स्तर

- पूरा वीडियो -14 LUFS।
- म्यूज़िक बोली से करीब 24 dB नीचे, और बोलते समय अपने आप और धीमा।
- माहौल की आवाज़: दिन में चिड़िया, रात में झींगुर।

## अब तक इस्तेमाल हुए म्यूज़िक

`py -3.12 setup.py --sounds` नीचे की सारी फ़ाइलें असली साइट से डाउनलोड करता है।

| नाम | बनाने वाला | लाइसेंस |
| --- | --- | --- |
| [Beautiful Indian Music](https://www.jamendo.com/track/1371452) | CHASMA | CC BY 3.0 |
| [Childrens Time -FREE MUSIC](https://www.jamendo.com/track/1210823) | ANtarcticbreeze | CC BY 3.0 |
| [Inspiring Progress](https://www.jamendo.com/track/1670591) | Soundrider/Dope | CC BY 3.0 |
| [Le Grand Village](https://www.jamendo.com/track/1262521) | Komiku | CC BY 3.0 |
| [Mystery-coat](https://www.jamendo.com/track/976819) | Abrids | CC BY 2.0 |
| [Paper Lantern](https://www.jamendo.com/track/1246470) | Devon Elizabeth | CC BY 3.0 |
| [StaRiverSun](https://www.jamendo.com/track/118257) | KraftiM | CC BY 3.0 |
| [Swinging Around](https://www.jamendo.com/track/2126278) | Daniel Bautista | CC BY 3.0 |

## अब तक इस्तेमाल हुए साउंड इफ़ेक्ट

| नाम | बनाने वाला | लाइसेंस |
| --- | --- | --- |
| [48.wav](https://freesound.org/people/adcbicycle/sounds/13900) | adcbicycle | CC0 |
| [A Step On Dirt.wav](https://freesound.org/people/MATRIXXX_/sounds/370367) | MATRIXXX_ | CC0 |
| [ANI - Champagne flute - Reversed, Ramped](https://freesound.org/people/ani_music/sounds/198386) | ani_music | CC0 |
| [ANI - Wine Glass - Hard](https://freesound.org/people/ani_music/sounds/198401) | ani_music | CC0 |
| [birds 1.wav](https://freesound.org/people/Dalibor/sounds/34180) | Dalibor | CC0 |
| [bubble pop out](https://freesound.org/people/tsidilin/sounds/254892) | tsidilin | CC0 |
| [Bubble Pop](https://freesound.org/people/Mafon2/sounds/253956) | Mafon2 | CC0 |
| [Camera Shutter](https://freesound.org/people/roachpowder/sounds/170229) | roachpowder | CC0 |
| [cloth flap](https://freesound.org/people/ssierra1202/sounds/391945) | ssierra1202 | CC0 |
| [Cow moo #3](https://freesound.org/people/spurioustransients/sounds/513557) | spurioustransients | CC0 |
| [crickets night short nice some skyline Montreal, Canada.flac](https://freesound.org/people/kyles/sounds/455685) | kyles | CC0 |
| [Crowd Ambience](https://freesound.org/people/Razorrekker/sounds/507457) | Razorrekker | CC0 |
| [digital_whoosh_soft.wav](https://freesound.org/people/ludvique/sounds/71852) | ludvique | CC0 |
| [dirt/gravel footstep 1](https://freesound.org/people/Yoyodaman234/sounds/166511) | Yoyodaman234 | CC0 |
| [dirt/gravel footstep 2](https://freesound.org/people/Yoyodaman234/sounds/166510) | Yoyodaman234 | CC0 |
| [Fire Fuse Ignite Flame](https://freesound.org/people/EminYILDIRIM/sounds/540828) | EminYILDIRIM | CC BY 4.0 |
| [Frying Pan Sizzle](https://freesound.org/people/BenjaminNelan/sounds/353124) | BenjaminNelan | CC0 |
| [Gasp 4.wav](https://freesound.org/people/jayfrosting/sounds/333396) | jayfrosting | CC0 |
| [GLEAM-GLOW-SFX-CHIME.wav](https://freesound.org/people/newagesoup/sounds/351408) | newagesoup | CC0 |
| [Man drinking coffee, then spits it back](https://freesound.org/people/Noscainum/sounds/331384) | Noscainum | CC0 |
| [Pots and Pans Clatter 1](https://freesound.org/people/OwlStorm/sounds/209002) | OwlStorm | CC0 |
| [Record Scratch #4](https://freesound.org/people/musicvision31/sounds/431777) | musicvision31 | CC0 |
| [ropes](https://freesound.org/people/ssierra1202/sounds/391946) | ssierra1202 | CC0 |
| [Scary Piano High Hit](https://freesound.org/people/tyops/sounds/448079) | tyops | CC BY 4.0 |
| [SFX Thrilling Build-Up and Hit 4 (Made at Paradise AIR).wav](https://freesound.org/people/RutgerMuller/sounds/367667) | RutgerMuller | CC0 |
| [Shovel.wav](https://freesound.org/people/abstraktgeneriert/sounds/213005) | abstraktgeneriert | CC0 |
| [Small Crowd Laughing](https://freesound.org/people/snakebarney/sounds/138112) | snakebarney | CC0 |
| [Sneeze 02.aiff](https://freesound.org/people/SoundCollectah/sounds/167641) | SoundCollectah | CC0 |
| [Soft UI Button Click](https://freesound.org/people/Jummit/sounds/528561) | Jummit | CC0 |
| [Sproing!!](https://freesound.org/people/se2001/sounds/514429) | se2001 | CC0 |
| [Swing 1_5](https://freesound.org/people/Joao_Janz/sounds/485250) | Joao_Janz | CC0 |
| [Torch - Ignite flame on](https://freesound.org/people/ldezem/sounds/386379) | ldezem | CC0 |
| [Trinkets jingling - single jingle - 221098_AshtiHari_SD100_Term4.wav](https://freesound.org/people/221098HariPotter/sounds/655593) | 221098HariPotter | CC BY 4.0 |
| [Trinkets jingling - Soft jingle - 221098_AshtiHari_SD100_Term4.wav](https://freesound.org/people/221098HariPotter/sounds/655574) | 221098HariPotter | CC BY 4.0 |
| [Wind Gust](https://freesound.org/people/crashoverride6/sounds/146932) | crashoverride6 | CC0 |
