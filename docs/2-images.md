# इमेज कहाँ से और कैसे बनवाएँ

| कहाँ से | कब इस्तेमाल करें | ध्यान दें |
| --- | --- | --- |
| **Meta AI** (meta.ai) | सबसे पहले यही। कैरेक्टर, बैकग्राउंड, प्रॉप, सब | एक साथ बहुत इमेज बनती हैं। चेहरा और स्टाइल अच्छा रखता है, पर शरीर की जगह थोड़ी खिसक सकती है |
| **Gemini** (gemini.google.com) | जब Meta AI की लिमिट हो जाए | कैरेक्टर की पुरानी इमेज साथ में लगाएँ |
| **Bing Image Creator** (bing.com/images/create) | बैकग्राउंड, प्रॉप, क्लोज़-अप | एक बार में एक प्रॉम्प्ट। पुरानी इमेज नहीं लगती, इसलिए कैरेक्टर के लिए नहीं |
| **Codex** (ChatGPT) | मुश्किल पोज़, जहाँ शरीर ठीक उसी जगह चाहिए | लिमिट जल्दी खत्म होती है। Claude पहले पूछेगा |

वेबसाइट आपके ब्राउज़र में खुलती हैं और Claude उन्हें "Claude in Chrome" एक्सटेंशन से चलाता है। लॉग इन आप खुद करते हैं।

हर साइट की शर्तें खुद देख लें कि इमेज कमाई वाले वीडियो में लगा सकते हैं या नहीं।

## Meta AI से एक साथ बहुत इमेज

एक-एक इमेज मत बनवाइए। Claude एक `.md` फ़ाइल में सारे प्रॉम्प्ट लिखता है, उसे रेफ़रेंस इमेज के साथ अपलोड करता है और सब इमेज एक ZIP में माँगता है। 10 इमेज करीब 3 मिनट में आ जाती हैं। करीब 10 इमेज का एक बैच अच्छा चलता है।

```markdown
# Image batch

Please generate ALL images below, one image per `## <name>` section, and give them back as ONE ZIP file.
Name every image exactly like its section title + `.png`. Do not skip or merge sections.

## Shared rules for every image
- Same drawing style as the attached style reference: clean bold black outlines, flat cel shading with soft gradients, bright saturated colours.
- NO text, NO letters, NO logos, NO watermark.
- Characters keep EXACTLY the same face, hair, clothes and colours as their attached sheet.
- Characters and props: completely flat plain white background, no shadow, nothing cropped.

## rig_boy
Refs: sheet_boy.png
(rig pose prompt)

## bg_village
(background prompt)
```

हरे पेड़ या सफ़ेद चीज़ काटनी हो तो सफ़ेद की जगह `flat solid MAGENTA background (#FF00FF)` माँगिए।

## कहानी के लिए कौन-कौन सी इमेज चाहिए

1. **कैरेक्टर शीट:** एक ही कैरेक्टर सामने से, तिरछा और बगल से। चेहरा और कपड़े इसी से तय होते हैं।
2. **रिग पोज़:** तिरछा खड़ा कैरेक्टर, हाथ शरीर से 20 डिग्री दूर, पैर अलग, मुँह बंद, सफ़ेद बैकग्राउंड। इसी को काटकर हाथ-पैर हिलाते हैं।
3. **बगल वाली इमेज:** चलने और दौड़ने के लिए।
4. **बड़े पोज़:** खुशी में हाथ ऊपर, हाथ जोड़ना, इशारा करना।
5. **चेहरे के भाव:** दुखी, गुस्सा, चिंतित, हैरान।
6. **खाली बैकग्राउंड:** नीचे के हिस्से में खुली ज़मीन, कोई कैरेक्टर नहीं।
7. **हर जगह के 2 से 4 एंगल:** पीछे से, पास से, नीचे से, दूर से।
8. **क्लोज़-अप:** ज़रूरी चीज़ें और सुराग।
9. **प्रॉप और टाइटल की इमेज।**

हर तरह की इमेज का आज़माया हुआ पूरा प्रॉम्प्ट `story-kit/script/rig_assets.json` के `styles` में है, और कैरेक्टर शीट का `story-kit/script/chars.json` में।

## Codex से

ChatGPT का Codex ऐप लगाकर लॉग इन कीजिए। फिर `story-kit/scripts/gen_chars.ps1` और `gen_rig_assets.ps1` ऊपर वाली फ़ाइलों से 6-6 इमेज साथ में बनाते हैं (एक इमेज करीब 80 सेकंड)।

## इमेज आने के बाद की जाँच

- सफ़ेद बैकग्राउंड कहीं बचा तो नहीं: हाथ और शरीर के बीच, पहिए के अंदर। `clean_white.py` और `clean_sprite_white.py` इसे हटाते हैं।
- इमेज में लिखावट न हो। AI की लिखावट अक्सर गलत होती है, इसलिए टेक्स्ट वीडियो में अलग से लगाते हैं।
- हर इमेज में चेहरा, कपड़े और उँगलियाँ सही हों।
