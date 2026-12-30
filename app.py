import hashlib, io, random
from urllib.parse import quote
import numpy as np
import streamlit as st
from PIL import Image
import engine as E

st.set_page_config(page_title="ProofScan", layout="centered")
OCR_MIN = 0.60  # starting value, to be tuned on real labels

THEMES = [
 ("Bandhani", "#F6DDB5", "#8E1B2A", "#F2A71B", "#1F3A7A", "<svg xmlns='http://www.w3.org/2000/svg' width='40' height='40'><circle cx='10' cy='10' r='3' fill='{b}' fill-opacity='.6'/><circle cx='30' cy='30' r='3' fill='{b}' fill-opacity='.6'/><circle cx='30' cy='10' r='1.8' fill='{a}' fill-opacity='.4'/><circle cx='10' cy='30' r='1.8' fill='{c}' fill-opacity='.4'/></svg>"),
 ("Block print", "#F3EBD8", "#1F3A7A", "#E2A72E", "#0E7C7B", "<svg xmlns='http://www.w3.org/2000/svg' width='64' height='64'><g transform='translate(16 16)'><path d='M0-11C9-4 9 7 0 11C-9 7-9-4 0-11Z' fill='{a}' fill-opacity='.18'/><circle r='2.5' fill='{b}' fill-opacity='.7'/></g><g transform='translate(48 48)'><path d='M0-11C9-4 9 7 0 11C-9 7-9-4 0-11Z' fill='{c}' fill-opacity='.18'/><circle r='2.5' fill='{b}' fill-opacity='.7'/></g></svg>"),
 ("Ikat", "#E3F0EA", "#0E5E5C", "#E0A030", "#B3261E", "<svg xmlns='http://www.w3.org/2000/svg' width='48' height='28'><polyline points='0,8 12,20 24,8 36,20 48,8' fill='none' stroke='{a}' stroke-opacity='.3' stroke-width='3'/><path d='M24 22l3 3-3 3-3-3z' fill='{c}' fill-opacity='.4'/><circle cx='6' cy='24' r='2' fill='{b}' fill-opacity='.7'/></svg>"),
 ("Kolam", "#FBE6EE", "#2F6B3A", "#E0457B", "#6B2A6B", "<svg xmlns='http://www.w3.org/2000/svg' width='48' height='48'><circle cx='12' cy='12' r='2' fill='{b}' fill-opacity='.7'/><circle cx='36' cy='12' r='2' fill='{b}' fill-opacity='.7'/><circle cx='12' cy='36' r='2' fill='{b}' fill-opacity='.7'/><circle cx='36' cy='36' r='2' fill='{b}' fill-opacity='.7'/><path d='M24 12L36 24L24 36L12 24Z' fill='none' stroke='{a}' stroke-opacity='.4' stroke-width='1.6'/></svg>"),
 ("Madhubani fish", "#FFF0C9", "#A8431B", "#E8A317", "#1E5F74", "<svg xmlns='http://www.w3.org/2000/svg' width='72' height='48'><ellipse cx='24' cy='24' rx='14' ry='8' fill='{a}' fill-opacity='.18'/><polygon points='38,24 50,15 50,33' fill='{a}' fill-opacity='.18'/><circle cx='17' cy='22' r='1.8' fill='{c}' fill-opacity='.7'/><path d='M60 14q6-8 8 0q-4 4-8 0z' fill='{c}' fill-opacity='.3'/><circle cx='62' cy='38' r='2' fill='{b}' fill-opacity='.7'/></svg>"),
 ("Kantha stitch", "#E4ECF7", "#1B3F7A", "#F28C28", "#0E7C7B", "<svg xmlns='http://www.w3.org/2000/svg' width='48' height='24'><path d='M0 6H48' stroke='{a}' stroke-opacity='.3' stroke-width='2' stroke-dasharray='5 4'/><path d='M0 18H48' stroke='{c}' stroke-opacity='.3' stroke-width='2' stroke-dasharray='5 4' stroke-dashoffset='4'/><circle cx='24' cy='12' r='1.8' fill='{b}' fill-opacity='.7'/></svg>")]

if "theme" not in st.session_state:
    st.session_state.theme = random.randrange(len(THEMES))
name, bg, a, b, c, svg = THEMES[st.session_state.theme]
st.markdown(f"""<style>
.stApp{{background-color:{bg};background-image:url("data:image/svg+xml,{quote(svg.format(a=a, b=b, c=c))}")}}
.block-container{{max-width:760px;background:#FFFBF0;border:2px dotted {c};border-radius:18px;padding:1.5rem 1.5rem 2rem;margin-top:1rem}}
h1{{font-weight:600}}
.pill{{border:1.5px solid;border-radius:10px;padding:10px 14px;font-size:1.15rem;font-weight:600;margin:8px 0}}
.v-care{{background:#FCE9B8;border-color:#8A5A00;color:#5C3A00}}.v-info{{background:#E7E9F2;border-color:#4A5578;color:#2B3350}}
.v-ok{{background:#D5F0EC;border-color:#0B6B69;color:#0B4F4E}}.v-flag{{background:#FBDADA;border-color:#A32D2D;color:#7A1410}}
.bd{{display:inline-block;border:1.5px solid #4A5578;border-radius:6px;padding:0 8px;font-size:.85rem;font-weight:700;margin-right:6px;background:#E7E9F2;color:#2B3350}}
.bd-DU{{background:#FFFBF0;border-style:dashed}}.bd-NV{{background:#FCE9B8;color:#5C3A00;border-color:#8A5A00}}
.bd-VER{{background:#D5F0EC;color:#0B4F4E;border-color:#0B6B69}}.bd-EVD{{background:#DCE6FA;color:#1F3A7A;border-color:#1F3A7A}}.bd-CF{{background:#FBDADA;color:#7A1410;border-color:#A32D2D}}
</style>""", unsafe_allow_html=True)

SAMPLES = {
 "Hydrating Face Serum": {"type": "Face serum, 30 ml, leave-on", "ing": "Aqua, Glycerin, Sodium Hyaluronate, Phenoxyethanol, Parfum",
   "front": "Eco-friendly. Made with recycled plastic.", "pack": "Plastic bottle with a resin code. Refill pack: not listed by the brand.",
   "alts": [("Fragrance-free serum, option A", 249, "Fragrance-free; same category; no official flags found"), ("Hydrating serum, option B", 399, "Fewer flagged ingredients; refill pack listed"), ("Hydrating serum, option C", 549, "Amounts printed on the label for two ingredients")]},
 "Millet Crunch Snack": {"type": "Packaged food, 40 g", "ing": "Millet flour, Sugar, Palm oil, Salt, Raising agent (INS 500)",
   "front": "Organic. Natural.", "pack": "Plastic wrapper. No recycling information printed.",
   "alts": [("Millet snack, option A", 30, "Organic mark and certification body shown on pack"), ("Millet snack, option B", 45, "Fewer additives listed"), ("Millet snack, option C", 60, "Pack names its material for recycling")]},
 "Coconut Hair Oil": {"type": "Hair oil, 200 ml, leave-on", "ing": "Cocos nucifera oil", "front": "100% natural.",
   "pack": "Glass bottle. Refill pack: not listed by the brand.",
   "alts": [("Coconut oil, refill pouch", 180, "Refill pack available"), ("Coconut oil, glass bottle", 320, "Glass bottle; same category"), ("Coconut oil, large pack", 650, "Lower plastic per ml, as stated by the brand; not verified")]}}

@st.cache_resource
def ocr_engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()

@st.cache_data(show_spinner="Reading the label")
def read_image(data: bytes):
    arr = np.array(Image.open(io.BytesIO(data)).convert("RGB"))
    res, _ = ocr_engine()(arr)
    if not res:
        return "", 0.0
    return " ".join(r[1] for r in res), sum(float(r[2]) for r in res) / len(res)

def badge(i):
    return f"<span class='bd bd-{i['status']}'>{E.STATUS[i['status']]}</span>{i['note']}"

def report(r, title, typ, front, pack, alts, skin):
    st.subheader(title); st.caption(typ)
    t1, t2, t3, t4 = st.tabs(["Verdict", "Ingredients", "Planet", "Options"])
    with t1:
        st.markdown(f"<div class='pill v-{r['v']}'>{E.VERDICT[r['v']]}</div>", unsafe_allow_html=True)
        l1, l2, l3 = E.summary(r)
        st.markdown(f"**What it has.** {l1}\n\n**What to know.** {l2}\n\n**Not checked.** {l3}")
        if skin == "Sensitive" and r["fragrance"]:
            st.info("You chose sensitive skin: a patch test is commonly advised with fragranced products.")
        st.caption(f"Amounts verified: 0 of {r['n']}  |  Official alerts: none checked in this demo")
    with t2:
        for i in r["items"]:
            st.markdown(f"**{i['name']}**  \n{i['fn']}  \n{badge(i)}", unsafe_allow_html=True)
            if i["entry"]:
                with st.expander(f"Know more about {i['name']}"):
                    e = i["entry"]
                    st.markdown(f"**Also listed as:** {', '.join(e['aliases'])}  \n**Category:** {e['category']}  \n**What it does:** {e['function']}")
                    st.markdown("**Regulatory limit:** " + ("a limit may apply in some product types. " if e["limit_may_apply"] else "") + "Data unavailable. " + e["source_note"])
                    st.markdown("**Sources:** none loaded yet.")
        with st.expander("What these labels mean"):
            for k, d in E.DEFS.items():
                st.markdown(f"<span class='bd bd-{k}'>{E.STATUS[k]}</span>{d}", unsafe_allow_html=True)
    with t3:
        cl = E.claims(front)
        for w, note in cl:
            st.markdown(f"**\u201c{w}\u201d**  \n{note}")
        if not cl:
            st.write("No environmental claims found in the text we read.")
        st.markdown(f"**Packaging.** {pack}")
    with t4:
        if alts is None:
            st.write("Options need a product database, which comes next. The sample products show how they will look.")
        else:
            cap = st.slider("Budget for options (rupees)", 0, 700, 300, 10)
            ok = [x for x in alts if x[1] <= cap]
            for n_, p_, why in ok:
                st.markdown(f"**{n_}**: {p_} rupees  \n{why}")
            st.caption("Sample prices, checked 29 Dec 2026. Options come only from the same category with no official flags." if ok else "No verified options in this budget. Move the slider right to widen it.")

st.title("ProofScan")
st.write("Read the label. Know what it says. Know what we could not check.")
skin = st.selectbox("Your skin, if you want to say (optional)", ["Skip", "Dry", "Oily", "Combination", "Normal", "Sensitive"])
src = st.radio("How would you like to scan?", ["Upload a photo", "Use the camera", "Type ingredients", "Try a sample"], horizontal=True)

text, front, conf, shown = "", "", None, False
if src in ("Upload a photo", "Use the camera"):
    f = st.file_uploader("Photo of the ingredient label", type=["jpg", "jpeg", "png", "webp"]) if src == "Upload a photo" else st.camera_input("Take a photo of the ingredient label")
    if f is not None:
        data = f.getvalue()
        if len(data) > 10 * 1024 * 1024:
            st.error("That image is larger than 10 MB. Please choose a smaller one.")
        else:
            st.image(data, caption="Your photo", width=260)
            raw, conf = read_image(data)
            front, text = raw, E.cut(raw)
            if conf < OCR_MIN:
                st.warning(f"This photo was hard to read (reading confidence {conf:.0%}). Please upload a clearer, brighter photo, or fix the text below and check it yourself.")
            elif not text:
                st.warning("We could not find an ingredient list. Try a closer, brighter photo, or type the ingredients.")
            else:
                st.caption(f"Reading confidence {conf:.0%}. Check the text below for mistakes.")
            key = hashlib.md5(data).hexdigest()
            text = st.text_area("Ingredients we read (fix any mistakes)", text, key=key)
            shown = st.button("Check these ingredients", type="primary")
elif src == "Type ingredients":
    text = st.text_area("Type or paste the ingredient list")
    front = text
    shown = st.button("Check these ingredients", type="primary")
else:
    pick = st.selectbox("Sample product (not a real brand)", list(SAMPLES))

if src == "Try a sample":
    s = SAMPLES[pick]
    report(E.analyse(s["ing"]), pick, s["type"] + " (sample product)", s["front"], s["pack"], s["alts"], skin)
elif shown and text.strip():
    r = E.analyse(text)
    report(r, "Your scanned label", f"{r['k']} of {r['n']} ingredients recognised", front, "Packaging was not read from this photo.", None, skin)

c1, c2 = st.columns([3, 1])
c1.caption(f"Today\u2019s textile: {name}")
if c2.button("Change pattern"):
    st.session_state.theme = (st.session_state.theme + 1) % len(THEMES); st.rerun()
st.caption("A working demo with sample data. Nothing here is a regulatory limit until a mentor checks it against the source text.")
