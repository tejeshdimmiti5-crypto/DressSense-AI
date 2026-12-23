import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { Shirt, Sparkles, Layers3, Palette, Plus, Trash2, Sun, CloudRain, Search, WandSparkles, Heart, ArrowUpRight, LoaderCircle } from "lucide-react";

const API_VALUE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const API = (/^https?:\/\//i.test(API_VALUE) ? API_VALUE : `https://${API_VALUE}`).replace(/\/+$/, "");
const MAX_IMAGE_BYTES = 8 * 1024 * 1024;
type Item = {id:number;name:string;category:string;color:string;season:string;occasion:string;image_url?:string};
type Look = {title:string;pieces:string[];styling_tip:string;disclaimer:string};
const occasions=["College","Office","Date night","Weekend","Wedding","Party","Travel"];
const styles=["Minimal","Smart casual","Streetwear","Classic","Bohemian","Quiet luxury"];
type Language = "en" | "te" | "hi";
const translations = {
 en: { "Discover":"Discover","My wardrobe":"My wardrobe","Color studio":"Color studio","Virtual try-on":"Virtual try-on","WORKSPACE":"WORKSPACE","Your style profile":"Your style profile","Personal collection":"Personal collection","API connected":"API connected","Local preview":"Local preview","Sign out":"Sign out","YOUR DAILY STYLE COMPANION":"YOUR DAILY STYLE COMPANION","Wear what":"Wear what","feels like you.":"feels like you.","Thoughtful outfit ideas, made from your wardrobe and shaped around your day.":"Thoughtful outfit ideas, made from your wardrobe and shaped around your day.","Create my look":"Create my look","Build your look":"Build your look","THE OCCASION":"THE OCCASION","YOUR AESTHETIC":"YOUR AESTHETIC","WEATHER":"WEATHER","Generate outfit":"Generate outfit","Styling...":"Styling...","In your wardrobe":"In your wardrobe","View all":"View all","My wardrobe title":"My wardrobe","Add a piece":"Add a piece","Color studio title":"Color studio","Virtual try-on title":"Virtual try-on","Find my palette":"Find my palette" },
 te: { "Discover":"అన్వేషించండి","My wardrobe":"నా వార్డ్‌రోబ్","Color studio":"రంగుల స్టూడియో","Virtual try-on":"వర్చువల్ ట్రై-ఆన్","WORKSPACE":"పని ప్రదేశం","Your style profile":"మీ స్టైల్ ప్రొఫైల్","Personal collection":"వ్యక్తిగత కలెక్షన్","API connected":"API కనెక్ట్ అయింది","Local preview":"లోకల్ ప్రివ్యూ","Sign out":"సైన్ అవుట్","YOUR DAILY STYLE COMPANION":"మీ రోజువారీ స్టైల్ సహచరి","Wear what":"మీకు నచ్చినదే","feels like you.":"మీలా అనిపించేది ధరించండి.","Thoughtful outfit ideas, made from your wardrobe and shaped around your day.":"మీ వార్డ్‌రోబ్ మరియు రోజువారీ సందర్భానికి సరిపోయే దుస్తుల సూచనలు.","Create my look":"నా లుక్ రూపొందించు","Build your look":"మీ లుక్‌ను రూపొందించండి","THE OCCASION":"సందర్భం","YOUR AESTHETIC":"మీ శైలి","WEATHER":"వాతావరణం","Generate outfit":"దుస్తుల కలయిక రూపొందించు","Styling...":"రూపొందిస్తోంది...","In your wardrobe":"మీ వార్డ్‌రోబ్‌లో","View all":"అన్నీ చూడండి","My wardrobe title":"నా వార్డ్‌రోబ్","Add a piece":"దుస్తును జోడించండి","Color studio title":"రంగుల స్టూడియో","Virtual try-on title":"వర్చువల్ ట్రై-ఆన్","Find my palette":"రంగుల కలయిక కనుగొనండి" },
 hi: { "Discover":"खोजें","My wardrobe":"मेरी अलमारी","Color studio":"कलर स्टूडियो","Virtual try-on":"वर्चुअल ट्राई-ऑन","WORKSPACE":"कार्यस्थान","Your style profile":"आपकी स्टाइल प्रोफ़ाइल","Personal collection":"व्यक्तिगत संग्रह","API connected":"API कनेक्ट है","Local preview":"लोकल प्रीव्यू","Sign out":"साइन आउट","YOUR DAILY STYLE COMPANION":"आपका रोज़ाना स्टाइल साथी","Wear what":"वही पहनें जो","feels like you.":"आपके जैसा महसूस हो।","Thoughtful outfit ideas, made from your wardrobe and shaped around your day.":"आपकी अलमारी और दिन के अनुसार सोच-समझकर तैयार किए गए आउटफिट सुझाव।","Create my look":"मेरा लुक बनाएं","Build your look":"अपना लुक बनाएं","THE OCCASION":"अवसर","YOUR AESTHETIC":"आपकी पसंदीदा शैली","WEATHER":"मौसम","Generate outfit":"आउटफिट बनाएं","Styling...":"तैयार हो रहा है...","In your wardrobe":"आपकी अलमारी में","View all":"सभी देखें","My wardrobe title":"मेरी अलमारी","Add a piece":"कपड़ा जोड़ें","Color studio title":"कलर स्टूडियो","Virtual try-on title":"वर्चुअल ट्राई-ऑन","Find my palette":"रंग संयोजन खोजें" }
} as const;
const extraTranslations: Record<Language, Record<string,string>> = {
  "en": {
    "YOUR PERSONAL STYLE STUDIO": "YOUR PERSONAL STYLE STUDIO",
    "Create your style space": "Create your style space",
    "Welcome back": "Welcome back",
    "Your wardrobe stays private to your account.": "Your wardrobe stays private to your account.",
    "Email address": "Email address",
    "Password": "Password",
    "Create account": "Create account",
    "Sign in": "Sign in",
    "Already have an account? Sign in": "Already have an account? Sign in",
    "New here? Create an account": "New here? Create an account",
    "At least 10 characters": "At least 10 characters",
    "THE OCCASION": "THE OCCASION",
    "YOUR AESTHETIC": "YOUR AESTHETIC",
    "WEATHER": "WEATHER",
    "College": "College",
    "Office": "Office",
    "Date night": "Date night",
    "Weekend": "Weekend",
    "Wedding": "Wedding",
    "Party": "Party",
    "Travel": "Travel",
    "Minimal": "Minimal",
    "Smart casual": "Smart casual",
    "Streetwear": "Streetwear",
    "Classic": "Classic",
    "Bohemian": "Bohemian",
    "Quiet luxury": "Quiet luxury",
    "Warm": "Warm",
    "Mild": "Mild",
    "Cool": "Cool",
    "Rainy": "Rainy",
    "Curated around your preferences and wardrobe.": "Curated around your preferences and wardrobe.",
    "YOUR CURATED LOOK": "YOUR CURATED LOOK",
    "Effortless, every day.": "Effortless, every day.",
    "Style, simplified.": "Style, simplified.",
    "MADE FOR YOUR MOMENT": "MADE FOR YOUR MOMENT",
    "THE EDIT / 001": "THE EDIT / 001",
    "THE PIECES THAT MAKE YOU": "THE PIECES THAT MAKE YOU",
    "A little inventory. A lot of possibilities.": "A little inventory. A lot of possibilities.",
    "EDIT WARDROBE PIECE": "EDIT WARDROBE PIECE",
    "ADD TO YOUR WARDROBE": "ADD TO YOUR WARDROBE",
    "Item name": "Item name",
    "Category": "Category",
    "Color": "Color",
    "Season": "Season",
    "Occasion": "Occasion",
    "Photo": "Photo",
    "(optional replacement)": "(optional replacement)",
    "(optional)": "(optional)",
    "Save changes": "Save changes",
    "Save piece": "Save piece",
    "Cancel": "Cancel",
    "Search your collection...": "Search your collection...",
    "Remove item": "Remove item",
    "No pieces found. Add your first wardrobe item.": "No pieces found. Add your first wardrobe item.",
    "PREVIEW YOUR NEXT LOOK": "PREVIEW YOUR NEXT LOOK",
    "Upload a clear photo of yourself and a garment photo. Your uploads and saved results are private to your account. Generating a preview sends both images to fal.ai for processing.": "Upload a clear photo of yourself and a garment photo. Your uploads and saved results are private to your account. Generating a preview sends both images to fal.ai for processing.",
    "Try-on provider connected · FASHN v1.6": "Try-on provider connected · FASHN v1.6",
    "Try-on provider not configured · Add FAL_KEY to the backend to enable paid generation.": "Try-on provider not configured · Add FAL_KEY to the backend to enable paid generation.",
    "YOUR PHOTO": "YOUR PHOTO",
    "GARMENT PHOTO": "GARMENT PHOTO",
    "Front-facing, well-lit full or upper-body photo.": "Front-facing, well-lit full or upper-body photo.",
    "Clear garment photo, preferably on a plain background.": "Clear garment photo, preferably on a plain background.",
    "GARMENT TYPE": "GARMENT TYPE",
    "Top": "Top",
    "Bottom": "Bottom",
    "One-piece / dress": "One-piece / dress",
    "Auto detect": "Auto detect",
    "I agree to send these photos to fal.ai for virtual try-on processing. I have permission to use both images.": "I agree to send these photos to fal.ai for virtual try-on processing. I have permission to use both images.",
    "Creating your look...": "Creating your look...",
    "Generate virtual try-on": "Generate virtual try-on",
    "AI-generated previews can differ from real fit, fabric drape and sizing. Generation uses a paid fal.ai FASHN v1.6 API when configured.": "AI-generated previews can differ from real fit, fabric drape and sizing. Generation uses a paid fal.ai FASHN v1.6 API when configured.",
    "A LITTLE COLOR THEORY": "A LITTLE COLOR THEORY",
    "Find combinations that make your favorite pieces work harder.": "Find combinations that make your favorite pieces work harder.",
    "CHOOSE A BASE COLOR": "CHOOSE A BASE COLOR",
    "STYLE IS PERSONAL. MAKE IT YOURS.": "STYLE IS PERSONAL. MAKE IT YOURS.",
    "STUDIO": "STUDIO",
    "PERSONAL STYLE STUDIO": "PERSONAL STYLE STUDIO"
  },
  "te": {
    "YOUR PERSONAL STYLE STUDIO": "మీ వ్యక్తిగత స్టైల్ స్టూడియో",
    "Create your style space": "మీ స్టైల్ స్థలాన్ని సృష్టించండి",
    "Welcome back": "తిరిగి స్వాగతం",
    "Your wardrobe stays private to your account.": "మీ దుస్తుల వివరాలు మీ ఖాతాలోనే గోప్యంగా ఉంటాయి.",
    "Email address": "ఈమెయిల్ చిరునామా",
    "Password": "పాస్‌వర్డ్",
    "Create account": "ఖాతా సృష్టించండి",
    "Sign in": "సైన్ ఇన్",
    "Already have an account? Sign in": "ఇప్పటికే ఖాతా ఉందా? సైన్ ఇన్ చేయండి",
    "New here? Create an account": "కొత్తవారా? ఖాతా సృష్టించండి",
    "At least 10 characters": "కనీసం 10 అక్షరాలు",
    "College": "కాలేజ్",
    "Office": "ఆఫీస్",
    "Date night": "డేట్ నైట్",
    "Weekend": "వారాంతం",
    "Wedding": "వివాహం",
    "Party": "పార్టీ",
    "Travel": "ప్రయాణం",
    "Minimal": "మినిమల్",
    "Smart casual": "స్మార్ట్ క్యాజువల్",
    "Streetwear": "స్ట్రీట్‌వేర్",
    "Classic": "క్లాసిక్",
    "Bohemian": "బోహీమియన్",
    "Quiet luxury": "సింపుల్ లగ్జరీ",
    "Warm": "వెచ్చగా",
    "Mild": "మితమైన",
    "Cool": "చల్లగా",
    "Rainy": "వర్షం",
    "Curated around your preferences and wardrobe.": "మీ అభిరుచులు, వార్డ్‌రోబ్ ఆధారంగా రూపొందించబడింది.",
    "YOUR CURATED LOOK": "మీ కోసం రూపొందించిన లుక్",
    "Effortless, every day.": "ప్రతి రోజూ సులభమైన స్టైల్.",
    "Style, simplified.": "స్టైల్ మరింత సులభం.",
    "MADE FOR YOUR MOMENT": "మీ సందర్భానికి అనుగుణంగా",
    "THE EDIT / 001": "ఎడిట్ / 001",
    "THE PIECES THAT MAKE YOU": "మీ స్టైల్‌ను నిర్మించే దుస్తులు",
    "A little inventory. A lot of possibilities.": "చిన్న కలెక్షన్. ఎన్నో అవకాశాలు.",
    "EDIT WARDROBE PIECE": "దుస్తును సవరించండి",
    "ADD TO YOUR WARDROBE": "వార్డ్‌రోబ్‌కు జోడించండి",
    "Item name": "దుస్తు పేరు",
    "Category": "వర్గం",
    "Color": "రంగు",
    "Season": "ఋతువు",
    "Occasion": "సందర్భం",
    "Photo": "ఫోటో",
    "(optional replacement)": "(మార్చడం ఐచ్ఛికం)",
    "(optional)": "(ఐచ్ఛికం)",
    "Save changes": "మార్పులను సేవ్ చేయండి",
    "Save piece": "దుస్తును సేవ్ చేయండి",
    "Cancel": "రద్దు చేయండి",
    "Search your collection...": "మీ కలెక్షన్‌లో వెతకండి...",
    "Remove item": "దుస్తును తొలగించండి",
    "No pieces found. Add your first wardrobe item.": "దుస్తులు కనబడలేదు. మొదటి దుస్తును జోడించండి.",
    "PREVIEW YOUR NEXT LOOK": "మీ తదుపరి లుక్‌ను చూడండి",
    "Upload a clear photo of yourself and a garment photo. Your uploads and saved results are private to your account. Generating a preview sends both images to fal.ai for processing.": "మీ ఫోటో మరియు దుస్తుల ఫోటోను అప్‌లోడ్ చేయండి. మీ ఫోటోలు మీ ఖాతాలో గోప్యంగా ఉంటాయి. ప్రివ్యూ కోసం రెండు ఫోటోలు fal.aiకు పంపబడతాయి.",
    "Try-on provider connected · FASHN v1.6": "ట్రై-ఆన్ సేవ కనెక్ట్ అయింది · FASHN v1.6",
    "Try-on provider not configured · Add FAL_KEY to the backend to enable paid generation.": "ట్రై-ఆన్ సేవ సెటప్ కాలేదు · చెల్లింపు జనరేషన్ కోసం బ్యాకెండ్‌లో FAL_KEY జోడించండి.",
    "YOUR PHOTO": "మీ ఫోటో",
    "GARMENT PHOTO": "దుస్తుల ఫోటో",
    "Front-facing, well-lit full or upper-body photo.": "ముందు వైపు నుంచి, మంచి వెలుతురులో తీసిన ఫోటో.",
    "Clear garment photo, preferably on a plain background.": "సాదా నేపథ్యంతో స్పష్టమైన దుస్తుల ఫోటో.",
    "GARMENT TYPE": "దుస్తుల రకం",
    "Top": "పై దుస్తులు",
    "Bottom": "క్రింది దుస్తులు",
    "One-piece / dress": "వన్-పీస్ / డ్రెస్",
    "Auto detect": "ఆటో గుర్తింపు",
    "I agree to send these photos to fal.ai for virtual try-on processing. I have permission to use both images.": "వర్చువల్ ట్రై-ఆన్ కోసం ఈ ఫోటోలను fal.aiకు పంపడానికి అంగీకరిస్తున్నాను. రెండు ఫోటోలను ఉపయోగించడానికి నాకు అనుమతి ఉంది.",
    "Creating your look...": "మీ లుక్ రూపొందుతోంది...",
    "Generate virtual try-on": "వర్చువల్ ట్రై-ఆన్ రూపొందించండి",
    "AI-generated previews can differ from real fit, fabric drape and sizing. Generation uses a paid fal.ai FASHN v1.6 API when configured.": "AI ప్రివ్యూ నిజమైన ఫిట్, వస్త్రపు పడటం, సైజుతో భిన్నంగా ఉండవచ్చు. సెటప్ చేసినప్పుడు చెల్లింపు fal.ai FASHN v1.6 API ఉపయోగించబడుతుంది.",
    "A LITTLE COLOR THEORY": "రంగుల సిద్ధాంతం",
    "Find combinations that make your favorite pieces work harder.": "మీకు ఇష్టమైన దుస్తులకు సరిపోయే రంగుల కలయికలను కనుగొనండి.",
    "CHOOSE A BASE COLOR": "ప్రధాన రంగును ఎంచుకోండి",
    "STYLE IS PERSONAL. MAKE IT YOURS.": "స్టైల్ వ్యక్తిగతమైనది. మీదిగా మార్చుకోండి.",
    "STUDIO": "స్టూడియో",
    "PERSONAL STYLE STUDIO": "వ్యక్తిగత స్టైల్ స్టూడియో"
  },
  "hi": {
    "YOUR PERSONAL STYLE STUDIO": "आपका व्यक्तिगत स्टाइल स्टूडियो",
    "Create your style space": "अपनी स्टाइल स्पेस बनाएं",
    "Welcome back": "वापसी पर स्वागत है",
    "Your wardrobe stays private to your account.": "आपकी अलमारी की जानकारी आपके खाते में निजी रहती है।",
    "Email address": "ईमेल पता",
    "Password": "पासवर्ड",
    "Create account": "खाता बनाएं",
    "Sign in": "साइन इन करें",
    "Already have an account? Sign in": "पहले से खाता है? साइन इन करें",
    "New here? Create an account": "यहाँ नए हैं? खाता बनाएं",
    "At least 10 characters": "कम से कम 10 अक्षर",
    "College": "कॉलेज",
    "Office": "ऑफिस",
    "Date night": "डेट नाइट",
    "Weekend": "सप्ताहांत",
    "Wedding": "शादी",
    "Party": "पार्टी",
    "Travel": "यात्रा",
    "Minimal": "मिनिमल",
    "Smart casual": "स्मार्ट कैज़ुअल",
    "Streetwear": "स्ट्रीटवियर",
    "Classic": "क्लासिक",
    "Bohemian": "बोहेमियन",
    "Quiet luxury": "सादगीपूर्ण लग्ज़री",
    "Warm": "गर्म",
    "Mild": "सामान्य",
    "Cool": "ठंडा",
    "Rainy": "बारिश",
    "Curated around your preferences and wardrobe.": "आपकी पसंद और अलमारी के अनुसार तैयार।",
    "YOUR CURATED LOOK": "आपके लिए चुना गया लुक",
    "Effortless, every day.": "हर दिन सहज स्टाइल।",
    "Style, simplified.": "स्टाइल अब आसान।",
    "MADE FOR YOUR MOMENT": "आपके खास पल के लिए",
    "THE EDIT / 001": "एडिट / 001",
    "THE PIECES THAT MAKE YOU": "आपकी पहचान बनाने वाले कपड़े",
    "A little inventory. A lot of possibilities.": "छोटा संग्रह, ढेरों संभावनाएँ।",
    "EDIT WARDROBE PIECE": "कपड़े में बदलाव करें",
    "ADD TO YOUR WARDROBE": "अपनी अलमारी में जोड़ें",
    "Item name": "कपड़े का नाम",
    "Category": "श्रेणी",
    "Color": "रंग",
    "Season": "मौसम",
    "Occasion": "अवसर",
    "Photo": "फोटो",
    "(optional replacement)": "(बदलना वैकल्पिक)",
    "(optional)": "(वैकल्पिक)",
    "Save changes": "बदलाव सेव करें",
    "Save piece": "कपड़ा सेव करें",
    "Cancel": "रद्द करें",
    "Search your collection...": "अपने संग्रह में खोजें...",
    "Remove item": "कपड़ा हटाएं",
    "No pieces found. Add your first wardrobe item.": "कोई कपड़ा नहीं मिला। अपना पहला कपड़ा जोड़ें।",
    "PREVIEW YOUR NEXT LOOK": "अपना अगला लुक देखें",
    "Upload a clear photo of yourself and a garment photo. Your uploads and saved results are private to your account. Generating a preview sends both images to fal.ai for processing.": "अपनी और कपड़े की साफ़ फोटो अपलोड करें। आपकी फोटो आपके खाते में निजी रहती हैं। प्रीव्यू बनाने के लिए दोनों फोटो fal.ai को भेजी जाती हैं।",
    "Try-on provider connected · FASHN v1.6": "ट्राई-ऑन सेवा जुड़ी है · FASHN v1.6",
    "Try-on provider not configured · Add FAL_KEY to the backend to enable paid generation.": "ट्राई-ऑन सेवा सेट नहीं है · भुगतान वाली सुविधा के लिए बैकएंड में FAL_KEY जोड़ें।",
    "YOUR PHOTO": "आपकी फोटो",
    "GARMENT PHOTO": "कपड़े की फोटो",
    "Front-facing, well-lit full or upper-body photo.": "सामने से ली गई, अच्छी रोशनी वाली फोटो।",
    "Clear garment photo, preferably on a plain background.": "सादे बैकग्राउंड पर कपड़े की साफ़ फोटो।",
    "GARMENT TYPE": "कपड़े का प्रकार",
    "Top": "ऊपरी कपड़ा",
    "Bottom": "निचला कपड़ा",
    "One-piece / dress": "वन-पीस / ड्रेस",
    "Auto detect": "अपने आप पहचानें",
    "I agree to send these photos to fal.ai for virtual try-on processing. I have permission to use both images.": "मैं वर्चुअल ट्राई-ऑन के लिए ये फोटो fal.ai को भेजने और दोनों फोटो इस्तेमाल करने की अनुमति देता/देती हूँ।",
    "Creating your look...": "आपका लुक बन रहा है...",
    "Generate virtual try-on": "वर्चुअल ट्राई-ऑन बनाएं",
    "AI-generated previews can differ from real fit, fabric drape and sizing. Generation uses a paid fal.ai FASHN v1.6 API when configured.": "AI प्रीव्यू असली फिट, कपड़े की बनावट और साइज़ से अलग हो सकता है। सेटअप होने पर भुगतान वाला fal.ai FASHN v1.6 API उपयोग होगा।",
    "A LITTLE COLOR THEORY": "रंगों का थोड़ा ज्ञान",
    "Find combinations that make your favorite pieces work harder.": "अपने पसंदीदा कपड़ों के लिए अच्छे रंग संयोजन खोजें।",
    "CHOOSE A BASE COLOR": "मुख्य रंग चुनें",
    "STYLE IS PERSONAL. MAKE IT YOURS.": "स्टाइल निजी है। इसे अपना बनाएं।",
    "STUDIO": "स्टूडियो",
    "PERSONAL STYLE STUDIO": "व्यक्तिगत स्टाइल स्टूडियो"
  }
};


const uiTranslations: Record<Language, Record<string,string>> = {
 en: {"Edit":"Edit","No pieces found. Add your first wardrobe item.":"No pieces found. Add your first wardrobe item.","YOUR PERSONAL COLLECTION":"YOUR PERSONAL COLLECTION","PREVIEW YOUR NEXT LOOK":"PREVIEW YOUR NEXT LOOK","A little inventory. A lot of possibilities.":"A little inventory. A lot of possibilities.","Category":"Category","Season":"Season","Occasion":"Occasion","top":"top","bottom":"bottom","dress":"dress","shoes":"shoes","outerwear":"outerwear","accessory":"accessory","all-season":"all-season","summer":"summer","winter":"winter","monsoon":"monsoon","spring":"spring","autumn":"autumn","casual":"casual","college":"college","office":"office","formal":"formal","party":"party","wedding":"wedding","travel":"travel","sport":"sport","A crisp neutral top":"A crisp neutral top","Tailored trousers or denim":"Tailored trousers or denim","Clean everyday shoes":"Clean everyday shoes"},
 te: {"Edit":"సవరించు","No pieces found. Add your first wardrobe item.":"దుస్తులు కనబడలేదు. మొదటి దుస్తును జోడించండి.","YOUR PERSONAL COLLECTION":"మీ వ్యక్తిగత కలెక్షన్","PREVIEW YOUR NEXT LOOK":"మీ తదుపరి లుక్‌ను చూడండి","A little inventory. A lot of possibilities.":"చిన్న కలెక్షన్. ఎన్నో అవకాశాలు.","Category":"వర్గం","Season":"ఋతువు","Occasion":"సందర్భం","top":"పై దుస్తులు","bottom":"క్రింది దుస్తులు","dress":"డ్రెస్","shoes":"చెప్పులు","outerwear":"పైగా వేసుకునే దుస్తులు","accessory":"అనుబంధం","all-season":"అన్ని ఋతువులు","summer":"వేసవి","winter":"శీతాకాలం","monsoon":"వర్షాకాలం","spring":"వసంతం","autumn":"శరదృతువు","casual":"క్యాజువల్","college":"కాలేజ్","office":"ఆఫీస్","formal":"ఫార్మల్","party":"పార్టీ","wedding":"వివాహం","travel":"ప్రయాణం","sport":"క్రీడలు","A crisp neutral top":"చక్కని న్యూట్రల్ టాప్","Tailored trousers or denim":"టైలర్డ్ ట్రౌజర్స్ లేదా డెనిమ్","Clean everyday shoes":"రోజువారీకి సరిపోయే షూస్"},
 hi: {"Edit":"संपादित करें","No pieces found. Add your first wardrobe item.":"कोई कपड़ा नहीं मिला। अपना पहला कपड़ा जोड़ें।","YOUR PERSONAL COLLECTION":"आपका व्यक्तिगत संग्रह","PREVIEW YOUR NEXT LOOK":"अपना अगला लुक देखें","A little inventory. A lot of possibilities.":"छोटा संग्रह, ढेरों संभावनाएँ।","Category":"श्रेणी","Season":"मौसम","Occasion":"अवसर","top":"ऊपरी कपड़ा","bottom":"निचला कपड़ा","dress":"ड्रेस","shoes":"जूते","outerwear":"ऊपरी परिधान","accessory":"सहायक वस्तु","all-season":"हर मौसम","summer":"गर्मी","winter":"सर्दी","monsoon":"मानसून","spring":"वसंत","autumn":"पतझड़","casual":"कैज़ुअल","college":"कॉलेज","office":"ऑफिस","formal":"औपचारिक","party":"पार्टी","wedding":"शादी","travel":"यात्रा","sport":"खेल","A crisp neutral top":"एक साफ़ न्यूट्रल टॉप","Tailored trousers or denim":"टेलर्ड ट्राउज़र या डेनिम","Clean everyday shoes":"रोज़मर्रा के साफ़ जूते"}
};


const feedbackTranslations: Record<Language, Record<string,string>> = {
 en: {"Check again":"Check again","Download result":"Download result","The server did not respond. Check your connection and try again.":"The server did not respond. Check your connection and try again.","Generation is taking longer than expected. Use Check again; you will not be charged twice.":"Generation is taking longer than expected. Use Check again; you will not be charged twice.","Virtual try-on is not enabled yet. The backend needs its FAL_KEY configured.":"Virtual try-on is not enabled yet. The backend needs its FAL_KEY configured.","Choose both a person photo and a garment photo.":"Choose both a person photo and a garment photo.","Each photo must be 8 MB or smaller.":"Each photo must be 8 MB or smaller.","Uploading your photos securely...":"Uploading your photos securely...","Your virtual outfit is being generated...":"Your virtual outfit is being generated...","Generation is taking longer than expected. You can try again shortly.":"Generation is taking longer than expected. You can try again shortly.","Your virtual try-on is ready.":"Your virtual try-on is ready.","Virtual try-on failed":"Virtual try-on failed","Could not sign in":"Could not sign in","Authentication failed":"Authentication failed","Keep your palette intentional: combine one statement piece with two versatile neutrals.":"Keep your palette intentional: combine one statement piece with two versatile neutrals.","Local styling fallback. Connect the API for saved wardrobe recommendations.":"Local styling fallback. Connect the API for saved wardrobe recommendations.","Wardrobe photos must be 8 MB or smaller.":"Wardrobe photos must be 8 MB or smaller.","Could not save wardrobe item":"Could not save wardrobe item","Could not remove this wardrobe item. Please try again.":"Could not remove this wardrobe item. Please try again.","Could not remove wardrobe item":"Could not remove wardrobe item","Choose language":"Choose language","Personal data is account-scoped":"Personal data is account-scoped","YOUR DAILY STYLE COMPANION":"YOUR DAILY STYLE COMPANION","YOUR PERSONAL COLLECTION":"YOUR PERSONAL COLLECTION","THE EDIT / 001":"THE EDIT / 001","01 — 03":"01 — 03","LOOK":"LOOK","NO. 01":"NO. 01","Color":"Color","Style is personal":"Style is personal","Your wardrobe is still loading. Please wait.":"Your wardrobe is still loading. Please wait.","Add a dress, or add both a top and bottom, before generating an outfit.":"Add a dress, or add both a top and bottom, before generating an outfit.","Add shoes to your wardrobe before generating a complete outfit.":"Add shoes to your wardrobe before generating a complete outfit."},
 te: {"Check again":"మళ్లీ తనిఖీ చేయండి","Download result":"ఫలితాన్ని డౌన్‌లోడ్ చేయండి","The server did not respond. Check your connection and try again.":"సర్వర్ స్పందించలేదు. మీ కనెక్షన్ తనిఖీ చేసి మళ్లీ ప్రయత్నించండి.","Generation is taking longer than expected. Use Check again; you will not be charged twice.":"జనరేషన్ ఎక్కువ సమయం తీసుకుంటోంది. మళ్లీ తనిఖీ చేయండి; రెండుసార్లు ఛార్జ్ పడదు.","Virtual try-on is not enabled yet. The backend needs its FAL_KEY configured.":"వర్చువల్ ట్రై-ఆన్ ఇంకా ప్రారంభించబడలేదు. బ్యాకెండ్‌లో FAL_KEY సెటప్ చేయాలి.","Choose both a person photo and a garment photo.":"వ్యక్తి ఫోటో మరియు దుస్తుల ఫోటో రెండింటినీ ఎంచుకోండి.","Each photo must be 8 MB or smaller.":"ప్రతి ఫోటో 8 MB లేదా అంతకంటే తక్కువ ఉండాలి.","Uploading your photos securely...":"మీ ఫోటోలు సురక్షితంగా అప్‌లోడ్ అవుతున్నాయి...","Your virtual outfit is being generated...":"మీ వర్చువల్ దుస్తుల లుక్ రూపొందుతోంది...","Generation is taking longer than expected. You can try again shortly.":"జనరేషన్‌కు కొంచెం ఎక్కువ సమయం పడుతోంది. కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.","Your virtual try-on is ready.":"మీ వర్చువల్ ట్రై-ఆన్ సిద్ధంగా ఉంది.","Virtual try-on failed":"వర్చువల్ ట్రై-ఆన్ విఫలమైంది","Could not sign in":"సైన్ ఇన్ చేయలేకపోయాము","Authentication failed":"ధృవీకరణ విఫలమైంది","Keep your palette intentional: combine one statement piece with two versatile neutrals.":"రంగుల సమతుల్యత కోసం ఒక ప్రత్యేకమైన దుస్తును రెండు న్యూట్రల్ రంగులతో కలపండి.","Local styling fallback. Connect the API for saved wardrobe recommendations.":"స్థానిక స్టైలింగ్ ప్రత్యామ్నాయం. వార్డ్‌రోబ్ సూచనల కోసం APIని కనెక్ట్ చేయండి.","Wardrobe photos must be 8 MB or smaller.":"వార్డ్‌రోబ్ ఫోటోలు 8 MB లేదా అంతకంటే తక్కువ ఉండాలి.","Could not save wardrobe item":"దుస్తును సేవ్ చేయలేకపోయాము","Could not remove this wardrobe item. Please try again.":"ఈ దుస్తును తొలగించలేకపోయాము. మళ్లీ ప్రయత్నించండి.","Could not remove wardrobe item":"దుస్తును తొలగించలేకపోయాము","Choose language":"భాషను ఎంచుకోండి","Personal data is account-scoped":"వ్యక్తిగత డేటా మీ ఖాతాకే పరిమితం","YOUR DAILY STYLE COMPANION":"మీ రోజువారీ స్టైల్ సహచరి","YOUR PERSONAL COLLECTION":"మీ వ్యక్తిగత కలెక్షన్","THE EDIT / 001":"ఎడిట్ / 001","01 — 03":"01 — 03","LOOK":"లుక్","NO. 01":"నం. 01","Color":"రంగు","Style is personal":"స్టైల్ వ్యక్తిగతమైనది","Your wardrobe is still loading. Please wait.":"మీ వార్డ్‌రోబ్ ఇంకా లోడ్ అవుతోంది. దయచేసి వేచి ఉండండి.","Add a dress, or add both a top and bottom, before generating an outfit.":"అవుట్‌ఫిట్ రూపొందించడానికి డ్రెస్ లేదా టాప్ మరియు బాటమ్ రెండింటినీ జోడించండి.","Add shoes to your wardrobe before generating a complete outfit.":"పూర్తి అవుట్‌ఫిట్ కోసం మీ వార్డ్‌రోబ్‌లో షూస్ జోడించండి."},
 hi: {"Check again":"फिर से जाँचें","Download result":"परिणाम डाउनलोड करें","The server did not respond. Check your connection and try again.":"सर्वर से जवाब नहीं मिला। अपना कनेक्शन जाँचकर फिर कोशिश करें।","Generation is taking longer than expected. Use Check again; you will not be charged twice.":"जनरेशन में ज़्यादा समय लग रहा है। फिर से जाँचें; दोबारा शुल्क नहीं लगेगा।","Virtual try-on is not enabled yet. The backend needs its FAL_KEY configured.":"वर्चुअल ट्राई-ऑन अभी चालू नहीं है। बैकएंड में FAL_KEY सेट करना होगा।","Choose both a person photo and a garment photo.":"व्यक्ति और कपड़े दोनों की फोटो चुनें।","Each photo must be 8 MB or smaller.":"हर फोटो 8 MB या उससे छोटी होनी चाहिए।","Uploading your photos securely...":"आपकी फोटो सुरक्षित रूप से अपलोड हो रही हैं...","Your virtual outfit is being generated...":"आपका वर्चुअल आउटफिट तैयार हो रहा है...","Generation is taking longer than expected. You can try again shortly.":"जनरेशन में अपेक्षा से अधिक समय लग रहा है। थोड़ी देर बाद फिर कोशिश करें।","Your virtual try-on is ready.":"आपका वर्चुअल ट्राई-ऑन तैयार है।","Virtual try-on failed":"वर्चुअल ट्राई-ऑन विफल हुआ","Could not sign in":"साइन इन नहीं हो सका","Authentication failed":"प्रमाणीकरण विफल हुआ","Keep your palette intentional: combine one statement piece with two versatile neutrals.":"रंगों का संतुलन रखें: एक खास कपड़े को दो न्यूट्रल रंगों के साथ पहनें।","Local styling fallback. Connect the API for saved wardrobe recommendations.":"लोकल स्टाइलिंग विकल्प। अलमारी के सुझावों के लिए API कनेक्ट करें।","Wardrobe photos must be 8 MB or smaller.":"अलमारी की फोटो 8 MB या उससे छोटी होनी चाहिए।","Could not save wardrobe item":"कपड़ा सेव नहीं हो सका","Could not remove this wardrobe item. Please try again.":"यह कपड़ा हटाया नहीं जा सका। फिर कोशिश करें।","Could not remove wardrobe item":"कपड़ा हटाया नहीं जा सका","Choose language":"भाषा चुनें","Personal data is account-scoped":"व्यक्तिगत डेटा आपके खाते तक सीमित है","YOUR DAILY STYLE COMPANION":"आपका रोज़ाना स्टाइल साथी","YOUR PERSONAL COLLECTION":"आपका व्यक्तिगत संग्रह","THE EDIT / 001":"एडिट / 001","01 — 03":"01 — 03","LOOK":"लुक","NO. 01":"नं. 01","Color":"रंग","Style is personal":"स्टाइल निजी है","Your wardrobe is still loading. Please wait.":"आपकी अलमारी लोड हो रही है। कृपया प्रतीक्षा करें।","Add a dress, or add both a top and bottom, before generating an outfit.":"आउटफिट बनाने के लिए ड्रेस या टॉप और बॉटम दोनों जोड़ें।","Add shoes to your wardrobe before generating a complete outfit.":"पूरा आउटफिट बनाने के लिए अपनी अलमारी में जूते जोड़ें।"}
};

export default function App(){
 const [items,setItems]=useState<Item[]>([]),[api,setApi]=useState(false),[active,setActive]=useState("Discover");
 const [wardrobeLoading,setWardrobeLoading]=useState(false),[wardrobeError,setWardrobeError]=useState(""),[generationError,setGenerationError]=useState("");
 const [language,setLanguage]=useState<Language>(()=>(localStorage.getItem("dresssense_language") as Language)||"en");
 const t=(key:string)=>feedbackTranslations[language][key] ?? uiTranslations[language][key] ?? extraTranslations[language][key] ?? (translations[language] as Record<string,string>)[key] ?? key;
 const [wardrobeImages,setWardrobeImages]=useState<Record<string,string>>({});
 const [token,setToken]=useState(()=>localStorage.getItem("dresssense_token")||""),[authMode,setAuthMode]=useState<"login"|"register">("register"),[email,setEmail]=useState(""),[password,setPassword]=useState(""),[authError,setAuthError]=useState("");
 const [uploadFile,setUploadFile]=useState<File|null>(null);
 const [personPhoto,setPersonPhoto]=useState<File|null>(null),[garmentPhoto,setGarmentPhoto]=useState<File|null>(null),[tryOnCategory,setTryOnCategory]=useState("tops"),[tryOnBusy,setTryOnBusy]=useState(false),[tryOnMessage,setTryOnMessage]=useState(""),[tryOnResult,setTryOnResult]=useState(""),[tryOnAvailable,setTryOnAvailable]=useState(false),[tryOnJob,setTryOnJob]=useState(""),[tryOnType,setTryOnType]=useState("png"),[tryOnSeconds,setTryOnSeconds]=useState(0),[previews,setPreviews]=useState<string[]>(["",""]);
 useEffect(()=>{if(!tryOnBusy)return;setTryOnSeconds(0);const timer=setInterval(()=>setTryOnSeconds(value=>value+1),1000);return()=>clearInterval(timer);},[tryOnBusy]);
 useEffect(()=>{const urls=[personPhoto,garmentPhoto].map(file=>file?URL.createObjectURL(file):"");setPreviews(urls);return()=>urls.forEach(url=>url&&URL.revokeObjectURL(url));},[personPhoto,garmentPhoto]);
 const [occasion,setOccasion]=useState("College"),[style,setStyle]=useState("Minimal"),[weather,setWeather]=useState("Mild");
 const [look,setLook]=useState<Look|null>(null),[loading,setLoading]=useState(false),[query,setQuery]=useState("");
 const [showForm,setShowForm]=useState(false),[editingId,setEditingId]=useState<number|null>(null),[form,setForm]=useState({name:"",category:"top",color:"white",season:"all-season",occasion:"casual"});
 const [color,setColor]=useState("navy"),[matches,setMatches]=useState<string[]>([]),[colorLoading,setColorLoading]=useState(false),[colorError,setColorError]=useState("");
 const [wardrobeSaving,setWardrobeSaving]=useState(false),[removingId,setRemovingId]=useState<number|null>(null);
 useEffect(()=>{fetch(API+"/health").then(r=>r.ok&&setApi(true)).catch(()=>setApi(false));},[]);
 useEffect(()=>{if(!token){setItems([]);setTryOnAvailable(false);setWardrobeLoading(false);setWardrobeError("");return;} let cancelled=false;const headers={Authorization:"Bearer "+token};setWardrobeLoading(true);setWardrobeError("");fetch(API+"/api/wardrobe",{headers}).then(async r=>{if(r.status===401){logout();return null;}const d=await r.json().catch(()=>null);if(!r.ok)throw Error(d?.detail||"Could not load your wardrobe");return d;}).then(d=>{if(!cancelled&&Array.isArray(d))setItems(d)}).catch(err=>{if(!cancelled)setWardrobeError(err instanceof Error?err.message:"Could not load your wardrobe");}).finally(()=>{if(!cancelled)setWardrobeLoading(false)});fetch(API+"/api/try-on/status",{headers}).then(r=>r.ok?r.json():null).then(d=>{if(!cancelled)setTryOnAvailable(Boolean(d?.available))}).catch(()=>{if(!cancelled)setTryOnAvailable(false)});return()=>{cancelled=true};},[token]);
 useEffect(()=>{if(!token||items.length===0){setWardrobeImages({});return;}let active=true;const urls:string[]=[];const load=async()=>{const entries=await Promise.all(items.filter(i=>i.image_url).map(async item=>{const r=await fetch(API+"/api/uploads/"+encodeURIComponent(item.image_url!),{headers:{Authorization:"Bearer "+token}});if(!r.ok)return null;const url=URL.createObjectURL(await r.blob());urls.push(url);return [item.image_url!,url] as const;}));if(active)setWardrobeImages(Object.fromEntries(entries.filter((entry):entry is readonly [string,string]=>entry!==null)));else urls.forEach(URL.revokeObjectURL);};load().catch(()=>{});return()=>{active=false;urls.forEach(URL.revokeObjectURL);};},[items,token]);
 useEffect(()=>()=>{if(tryOnResult)URL.revokeObjectURL(tryOnResult);},[tryOnResult]);
 function logout(){localStorage.removeItem("dresssense_token");setToken("");setItems([]);setWardrobeImages({});setTryOnResult("");setTryOnMessage("");setPersonPhoto(null);setGarmentPhoto(null);setTryOnBusy(false);setTryOnJob("");setActive("Discover");}
 async function prepareImage(file:File):Promise<File>{if(file.size<=MAX_IMAGE_BYTES)return file;
 /* Phone photos often exceed the upload limit, so shrink them in the browser. */
 const bitmap=await createImageBitmap(file,{imageOrientation:"from-image"});const scale=Math.min(1,2000/Math.max(bitmap.width,bitmap.height));const canvas=document.createElement("canvas");canvas.width=Math.round(bitmap.width*scale);canvas.height=Math.round(bitmap.height*scale);const context=canvas.getContext("2d")!;context.fillStyle="#fff";context.fillRect(0,0,canvas.width,canvas.height);context.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();const blob=await new Promise<Blob|null>(resolve=>canvas.toBlob(resolve,"image/jpeg",0.9));if(!blob||blob.size>MAX_IMAGE_BYTES)throw Error(t("Each photo must be 8 MB or smaller."));return new File([blob],"photo.jpg",{type:"image/jpeg"});}
 async function request(url:string,init:RequestInit={}){const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),90000);try{return await fetch(API+url,{...init,headers:{Authorization:"Bearer "+token,...init.headers},signal:controller.signal});}catch{throw Error(t("The server did not respond. Check your connection and try again."));}finally{clearTimeout(timer);}}
 async function waitForResult(requestId:string){setTryOnMessage(t("Your virtual outfit is being generated..."));let failures=0;const deadline=Date.now()+4*60*1000;while(Date.now()<deadline){await new Promise(resolve=>setTimeout(resolve,3000));let poll:Response;try{poll=await request("/api/try-on/"+requestId);}catch(err){if(++failures>=3)throw err;continue;}const result:any=await poll.json().catch(()=>null);if(!poll.ok){/* A brief provider outage should not lose a paid job. */if(poll.status>=500&&++failures<3)continue;throw Error(result?.detail||"Could not check try-on status");}failures=0;if(result?.status==="FAILED"){setTryOnJob("");throw Error(result.error||"Try-on generation failed");}if(result?.status==="COMPLETED"){if(!result.images?.length)throw Error("The provider returned no image");const image=await request(result.images[0].url);if(!image.ok)throw Error("Could not load your generated image");const blob=await image.blob();setTryOnType(blob.type.split("/")[1]?.replace("jpeg","jpg")||"png");setTryOnResult(URL.createObjectURL(blob));setTryOnJob("");setTryOnMessage(t("Your virtual try-on is ready."));return;}if(!["IN_QUEUE","IN_PROGRESS"].includes(result?.status))throw Error("The try-on service returned an unknown job status.");}throw Error(t("Generation is taking longer than expected. Use Check again; you will not be charged twice."));}
 async function runTryOn(e:FormEvent){e.preventDefault();if(!tryOnAvailable){setTryOnMessage(t("Virtual try-on is not enabled yet. The backend needs its FAL_KEY configured."));return;}if(!personPhoto||!garmentPhoto){setTryOnMessage(t("Choose both a person photo and a garment photo."));return;}setTryOnBusy(true);setTryOnJob("");setTryOnResult("");setTryOnMessage(t("Uploading your photos securely..."));try{const upload=async(file:File)=>{const fd=new FormData();fd.append("file",await prepareImage(file));const r=await request("/api/uploads",{method:"POST",body:fd});const data=await r.json().catch(()=>null);if(!r.ok)throw Error(data?.detail||"Image upload failed");if(!data?.filename)throw Error("Upload response did not include an image filename.");return data.filename;};const person=await upload(personPhoto),garment=await upload(garmentPhoto);const start=await request("/api/try-on",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({person_image:person,garment_image:garment,category:tryOnCategory})});const started=await start.json().catch(()=>null);if(!start.ok)throw Error(typeof started?.detail==="string"?started.detail:"Could not start try-on");if(!started?.request_id)throw Error("The try-on service did not return a request ID.");setTryOnJob(started.request_id);await waitForResult(started.request_id);}catch(err){setTryOnMessage(err instanceof Error?err.message:t("Virtual try-on failed"));}finally{setTryOnBusy(false);}}
 async function checkAgain(){setTryOnBusy(true);try{await waitForResult(tryOnJob);}catch(err){setTryOnMessage(err instanceof Error?err.message:t("Virtual try-on failed"));}finally{setTryOnBusy(false);}}
 async function authenticate(e:FormEvent){e.preventDefault();setAuthError("");try{const r=await fetch(API+"/api/auth/"+authMode,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:email.trim().toLowerCase(),password})});const d=await r.json().catch(()=>null);if(!r.ok)throw Error(d?.detail||t("Could not sign in"));if(!d?.access_token)throw Error("Authentication response did not include a session token.");localStorage.setItem("dresssense_token",d.access_token);setToken(d.access_token);setPassword("");setAuthMode("login");}catch(err){setAuthError(err instanceof Error?err.message:t("Authentication failed"));}}
 const visible=useMemo(()=>items.filter(i=>[i.name,i.category,i.color].join(" ").toLowerCase().includes(query.toLowerCase())),[items,query]);
 async function generate(){if(loading)return;setGenerationError("");if(wardrobeLoading){setGenerationError(t("Your wardrobe is still loading. Please wait."));return;}const hasDress=items.some(i=>i.category==="dress"),hasTop=items.some(i=>i.category==="top"),hasBottom=items.some(i=>i.category==="bottom"),hasShoes=items.some(i=>i.category==="shoes");if(!hasDress&&!(hasTop&&hasBottom)){setGenerationError(t("Add a dress, or add both a top and bottom, before generating an outfit."));setActive("My wardrobe");return;}if(!hasShoes){setGenerationError(t("Add shoes to your wardrobe before generating a complete outfit."));setActive("My wardrobe");return;}setLoading(true);try{const r=await fetch(API+"/api/recommendations",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({occasion,style,weather,wardrobe:items.map(({name,category,color,season,occasion})=>({name,category,color,season,occasion}))})});const data=await r.json().catch(()=>null);if(!r.ok)throw Error(data?.detail||"Could not generate an outfit. Please try again.");if(!Array.isArray(data?.pieces)||data.pieces.length===0)throw Error("The styling service returned an incomplete outfit.");setLook(data)}catch(err){setLook(null);setGenerationError(err instanceof Error?err.message:"Could not generate an outfit. Please try again.")}finally{setLoading(false)}}
 function resetWardrobeForm(){setEditingId(null);setUploadFile(null);setForm({name:"",category:"top",color:"white",season:"all-season",occasion:"casual"});setAuthError("");}
 function startEdit(item:Item){setEditingId(item.id);setForm({name:item.name,category:item.category,color:item.color,season:item.season||"all-season",occasion:item.occasion||"casual"});setUploadFile(null);setAuthError("");setShowForm(true);}
 async function addItem(e:FormEvent){e.preventDefault();if(wardrobeSaving)return;setAuthError("");if(uploadFile&&uploadFile.size>MAX_IMAGE_BYTES){setAuthError(t("Wardrobe photos must be 8 MB or smaller."));return;}setWardrobeSaving(true);try{const existing=items.find(item=>item.id===editingId);let image_url=existing?.image_url||"";if(uploadFile){const fd=new FormData();fd.append("file",uploadFile);const up=await fetch(API+"/api/uploads",{method:"POST",headers:{Authorization:"Bearer "+token},body:fd});const uploaded=await up.json().catch(()=>null);if(!up.ok)throw Error(uploaded?.detail||"Image upload failed");image_url=uploaded?.filename;if(!image_url)throw Error("Upload response did not include an image filename.");}const editing=editingId!==null;const r=await fetch(API+"/api/wardrobe"+(editing?"/"+editingId:""),{method:editing?"PATCH":"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({...form,name:form.name.trim(),color:form.color.trim(),image_url})});const d=await r.json().catch(()=>null);if(!r.ok)throw Error(d?.detail||t("Could not save wardrobe item"));if(!d?.id)throw Error("The server did not confirm the saved wardrobe item.");setItems(v=>editing?v.map(item=>item.id===d.id?d:item):[d,...v]);setWardrobeError("");resetWardrobeForm();setShowForm(false);}catch(err){setAuthError(err instanceof Error?err.message:"Could not save wardrobe item");}finally{setWardrobeSaving(false);}}
 async function remove(id:number){if(removingId!==null)return;setRemovingId(id);setWardrobeError("");try{if(id>0){const response=await fetch(API+"/api/wardrobe/"+id,{method:"DELETE",headers:{Authorization:"Bearer "+token}});if(!response.ok){const data=await response.json().catch(()=>null);throw Error(data?.detail||t("Could not remove this wardrobe item. Please try again."));}}setItems(v=>v.filter(i=>i.id!==id));}catch(err){setWardrobeError(err instanceof Error?err.message:t("Could not remove wardrobe item"));}finally{setRemovingId(null);}}
 async function match(){if(colorLoading)return;setColorLoading(true);setColorError("");setMatches([]);try{const r=await fetch(API+"/api/color-match",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({base_color:color,occasion})});const d=await r.json().catch(()=>null);if(!r.ok)throw Error(d?.detail||"Could not build your color palette.");if(!Array.isArray(d?.matches)||d.matches.length===0)throw Error("The color service returned no matching colors.");setMatches(d.matches)}catch(err){setColorError(err instanceof Error?err.message:"Could not build your color palette. Please try again.");}finally{setColorLoading(false)}}
 return !token ? <div className="auth-screen"><form className="auth-card" onSubmit={authenticate}><div className="brand-mark auth-mark"><Shirt size={22}/></div><div className="eyebrow">{t("YOUR PERSONAL STYLE STUDIO")}</div><h1>{authMode==="register"?t("Create your style space"):t("Welcome back")}</h1><p>{t("Your wardrobe stays private to your account.")}</p><label>{t("Email address")}</label><input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/><label>{t("Password")}</label><input type="password" required minLength={10} autoComplete={authMode==="register"?"new-password":"current-password"} value={password} onChange={e=>setPassword(e.target.value)} placeholder={t("At least 10 characters")}/>{authError&&<div className="auth-error">{authError}</div>}<button className="primary auth-submit" type="submit">{authMode==="register"?t("Create account"):t("Sign in")} <ArrowUpRight size={16}/></button><button className="auth-switch" type="button" onClick={()=>{setAuthMode(authMode==="register"?"login":"register");setAuthError("");}}>{authMode==="register"?t("Already have an account? Sign in"):t("New here? Create an account")}</button><small className="auth-foot">DressSense AI · {t("Personal data is account-scoped")}</small></form></div> : <div className="app-shell"><aside className="sidebar"><a className="brand" href="#"><span className="brand-mark"><Shirt size={21}/></span><span>DRESSSENSE<small>PERSONAL STYLE STUDIO</small></span></a><div className="side-label">{t("WORKSPACE")}</div>{[{name:"Discover",icon:Sparkles},{name:"My wardrobe",icon:Layers3},{name:"Color studio",icon:Palette},{name:"Virtual try-on",icon:WandSparkles}].map(n=><button key={n.name} className={"nav-link "+(active===n.name?"active":"")} onClick={()=>setActive(n.name)}><n.icon size={17}/>{t(n.name as keyof typeof translations.en)}</button>)}<div className="sidebar-bottom"><div className="profile-dot">T</div><div><b>{t("Your style profile")}</b><small>{t("Personal collection")}</small></div><span className="online-dot"/></div></aside>
 <main className="main"><header className="topbar"><div className="crumb">STUDIO <span>/</span> {t(active as keyof typeof translations.en).toUpperCase()}</div><div className="top-actions"><select className="language-select" aria-label={t("Choose language")} value={language} onChange={e=>{const next=e.target.value as Language;setLanguage(next);localStorage.setItem("dresssense_language",next);}}><option value="en">EN</option><option value="te">తెలుగు</option><option value="hi">हिन्दी</option></select><span className={"api-status "+(api?"online":"offline")}><i/>{api?t("API connected"):t("Local preview")}</span><button className="avatar" onClick={logout} title={t("Sign out")}>T</button></div></header>
 {active==="Discover"&&<><section className="hero"><div className="hero-copy"><div className="eyebrow"><span/> {t("YOUR DAILY STYLE COMPANION")}</div><h1>{t("Wear what")}<br/><em>{t("feels like you.")}</em></h1><p>{t("Thoughtful outfit ideas, made from your wardrobe and shaped around your day.")}</p><button className="primary" onClick={generate} disabled={loading||wardrobeLoading}><WandSparkles size={17}/> {t("Create my look")} <ArrowUpRight size={16}/></button></div><div className="hero-visual"><div className="hero-image"/><div className="image-caption"><span>{t("THE EDIT / 001")}</span><b>{t("Effortless, every day.")}</b></div><div className="floating-note"><Sparkles size={15}/><span>{t("Style, simplified.")}</span></div></div></section>
 <section className="section"><div className="section-head"><div><div className="eyebrow">{t("MADE FOR YOUR MOMENT")}</div><h2>{t("Build your look")}</h2></div><span className="step-count">{t("01 — 03")}</span></div><div className="builder-grid"><div className="field-card"><label>{t("THE OCCASION")}</label><div className="choice-grid">{occasions.map(o=><button key={o} onClick={()=>setOccasion(o)} className={occasion===o?"selected":""}>{t(o)}</button>)}</div></div><div className="field-card"><label>{t("YOUR AESTHETIC")}</label><div className="choice-grid">{styles.map(s=><button key={s} onClick={()=>setStyle(s)} className={style===s?"selected":""}>{t(s)}</button>)}</div><label className="weather-label">{t("WEATHER")}</label><div className="weather-options">{["Warm","Mild","Cool","Rainy"].map(w=><button className={weather===w?"selected":""} onClick={()=>setWeather(w)} key={w}>{w==="Rainy"?<CloudRain size={15}/>:<Sun size={15}/>} {t(w)}</button>)}</div></div></div><div className="generate-row"><span>{t("Curated around your preferences and wardrobe.")}</span><button className="primary" onClick={generate} disabled={loading||wardrobeLoading}>{loading?<LoaderCircle className="spin" size={17}/>:<Sparkles size={17}/>} {loading?t("Styling..."):t("Generate outfit")}</button></div>{generationError&&<p className="auth-error" role="alert">{generationError}</p>}{wardrobeError&&<p className="auth-error" role="alert">{wardrobeError}</p>}{look&&<div className="look-result"><div><div className="eyebrow">{t("YOUR CURATED LOOK")}</div><h3>{look.title}</h3><div className="look-pieces">{look.pieces.map((p,i)=><div className="piece" key={i}><span>0{i+1}</span>{p}</div>)}</div><p>{look.styling_tip}</p><small>{look.disclaimer}</small></div><div className="look-stamp"><Sparkles size={24}/><b>{t("LOOK")}<br/>{t("NO. 01")}</b></div></div>}</section>
 <section className="section wardrobe-preview"><div className="section-head"><div><div className="eyebrow">{t("YOUR PERSONAL COLLECTION")}</div><h2>{t("In your wardrobe")}</h2></div><button className="text-button" onClick={()=>setActive("My wardrobe")}>{t("View all")} <ArrowUpRight size={15}/></button></div><div className="wardrobe-mini">{items.slice(0,4).map((i,n)=><div className="mini-item" key={i.id}><div className={"item-art art-"+(n%4)}>{i.image_url&&wardrobeImages[i.image_url]?<img src={wardrobeImages[i.image_url]} alt={i.name}/>:<Shirt size={35}/>}</div><b>{i.name}</b><small>{i.category} · {i.color}</small></div>)}</div></section></>}
 {active==="My wardrobe"&&<section className="page-section"><div className="section-head"><div><div className="eyebrow">{t("THE PIECES THAT MAKE YOU")}</div><h1>{t("My wardrobe title")}</h1><p className="muted">{t("A little inventory. A lot of possibilities.")}</p>{wardrobeLoading&&<p className="muted" role="status">Loading your wardrobe...</p>}{wardrobeError&&<p className="auth-error" role="alert">{wardrobeError}</p>}{generationError&&<p className="auth-error" role="alert">{generationError}</p>}</div><button className="primary" onClick={()=>{if(showForm){setShowForm(false);resetWardrobeForm();}else{resetWardrobeForm();setShowForm(true);}}}><Plus size={17}/> {t("Add a piece")}</button></div>{showForm&&<form className="add-form" onSubmit={addItem}><div className="form-heading">{editingId!==null?t("EDIT WARDROBE PIECE"):t("ADD TO YOUR WARDROBE")}</div><input required placeholder={t("Item name")} value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/><select aria-label={t("Category")} value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{["top","bottom","dress","shoes","outerwear","accessory"].map(x=><option key={x} value={x}>{t(x)}</option>)}</select><input required placeholder={t("Color")} value={form.color} onChange={e=>setForm({...form,color:e.target.value})}/><select aria-label={t("Season")} value={form.season} onChange={e=>setForm({...form,season:e.target.value})}>{["all-season","summer","winter","monsoon","spring","autumn"].map(x=><option key={x} value={x}>{t(x)}</option>)}</select><select aria-label={t("Occasion")} value={form.occasion} onChange={e=>setForm({...form,occasion:e.target.value})}>{["casual","college","office","formal","party","wedding","travel","sport"].map(x=><option key={x} value={x}>{x}</option>)}</select><label className="photo-field">{t("Photo")} {editingId!==null&&items.find(item=>item.id===editingId)?.image_url?t("(optional replacement)"):t("(optional)")}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>setUploadFile(e.target.files?.[0]||null)}/></label><button className="primary" disabled={wardrobeSaving}>{wardrobeSaving?<LoaderCircle className="spin" size={17}/>:null}{wardrobeSaving?t("Saving..."):editingId!==null?t("Save changes"):t("Save piece")}</button><button type="button" className="text-button" onClick={()=>{setShowForm(false);resetWardrobeForm();}}>{t("Cancel")}</button>{authError&&<p className="auth-error">{authError}</p>}</form>}<div className="search-box"><Search size={17}/><input placeholder={t("Search your collection...")} value={query} onChange={e=>setQuery(e.target.value)}/></div><div className="wardrobe-grid">{visible.map((i,n)=><article className="wardrobe-card" key={i.id}><div className={"wardrobe-art art-"+(n%4)}>{i.image_url&&wardrobeImages[i.image_url]?<img src={wardrobeImages[i.image_url]} alt={i.name}/>:<Shirt size={55}/>}<button onClick={()=>remove(i.id)} disabled={removingId===i.id} aria-label={t("Remove item")}>{removingId===i.id?<LoaderCircle className="spin" size={16}/>:<Trash2 size={16}/>}</button></div><div className="wardrobe-meta"><div><b>{i.name}</b><small>{t(i.category)} · {i.color} · {t(i.season||"all-season")}</small><small>{t(i.occasion||"casual")}</small></div><div className="wardrobe-actions"><button type="button" className="text-button" onClick={()=>startEdit(i)}>{t("Edit")}</button><Heart size={17}/></div></div></article>)}</div>{visible.length===0&&<p className="muted">{t("No pieces found. Add your first wardrobe item.")}</p>}</section>}
 {active==="Virtual try-on"&&<section className="page-section"><div className="eyebrow">{t("PREVIEW YOUR NEXT LOOK")}</div><h1>{t("Virtual try-on title")}</h1><p className="muted">{t("Upload a clear photo of yourself and a garment photo. Your uploads and saved results are private to your account. Generating a preview sends both images to fal.ai for processing.")}</p><p className="muted">{tryOnAvailable?t("Try-on provider connected · FASHN v1.6"):t("Try-on provider not configured · Add FAL_KEY to the backend to enable paid generation.")}</p><form className="tryon-panel" onSubmit={runTryOn}><div className="tryon-inputs"><label>{t("YOUR PHOTO")}<input type="file" accept="image/jpeg,image/png,image/webp" required onChange={e=>setPersonPhoto(e.target.files?.[0]||null)}/><small>{t("Front-facing, well-lit full or upper-body photo.")}</small>{previews[0]&&<img className="tryon-preview" src={previews[0]} alt="Selected person photo"/>}</label><label>{t("GARMENT PHOTO")}<input type="file" accept="image/jpeg,image/png,image/webp" required onChange={e=>setGarmentPhoto(e.target.files?.[0]||null)}/><small>{t("Clear garment photo, preferably on a plain background.")}</small>{previews[1]&&<img className="tryon-preview" src={previews[1]} alt="Selected garment photo"/>}</label></div><label className="tryon-category">{t("GARMENT TYPE")}<select value={tryOnCategory} onChange={e=>setTryOnCategory(e.target.value)}><option value="tops">{t("Top")}</option><option value="bottoms">{t("Bottom")}</option><option value="one-pieces">{t("One-piece / dress")}</option><option value="auto">{t("Auto detect")}</option></select></label><label className="tryon-consent"><input type="checkbox" required/> {t("I agree to send these photos to fal.ai for virtual try-on processing. I have permission to use both images.")}</label><button className="primary" disabled={tryOnBusy||!tryOnAvailable}>{tryOnBusy?<LoaderCircle className="spin" size={17}/>:<WandSparkles size={17}/>} {tryOnBusy?t("Creating your look..."):t("Generate virtual try-on")}</button>{tryOnBusy&&<div className="tryon-progress"><progress aria-label="Try-on progress"/><span>{tryOnSeconds}s</span></div>}{tryOnMessage&&<p className="tryon-message" role="status" aria-live="polite">{tryOnMessage}</p>}{tryOnJob&&!tryOnBusy&&<button type="button" className="primary" onClick={checkAgain}>{t("Check again")}</button>}{tryOnResult&&<img className="tryon-result" src={tryOnResult} alt="Generated virtual try-on result"/>}{tryOnResult&&<a className="primary tryon-download" href={tryOnResult} download={"dresssense-try-on."+tryOnType}>{t("Download result")}</a>}<small className="tryon-note">{t("AI-generated previews can differ from real fit, fabric drape and sizing. Generation uses a paid fal.ai FASHN v1.6 API when configured.")}</small></form></section>}{active==="Color studio"&&<section className="page-section"><div className="eyebrow">{t("A LITTLE COLOR THEORY")}</div><h1>{t("Color studio title")}</h1><p className="muted">{t("Find combinations that make your favorite pieces work harder.")}</p><div className="color-panel"><label>{t("CHOOSE A BASE COLOR")}</label><div className="swatches">{["navy","black","white","green","beige","pink","brown","blue"].map(c=><button className={"swatch "+(color===c?"chosen":"")} style={{background:c}} onClick={()=>setColor(c)} aria-label={c} title={c}/>)}</div><p className="color-name">{color}</p><button className="primary" onClick={match} disabled={colorLoading}>{colorLoading?<LoaderCircle className="spin" size={17}/>:<Palette size={17}/>} {colorLoading?t("Finding colors..."):t("Find my palette")}</button>{colorError&&<p className="auth-error" role="alert">{colorError}</p>}{matches.length>0&&<div className="match-row">{matches.map(c=><div key={c}><span style={{background:c}}/><b>{c}</b></div>)}</div>}</div></section>}
 <footer> <span>© 2026 DRESSSENSE AI</span><span>{t("STYLE IS PERSONAL. MAKE IT YOURS.")}</span></footer></main></div>
}