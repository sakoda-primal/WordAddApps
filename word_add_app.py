import streamlit as st
from notion_client import Client


token = st.secrets["TOKEN"]
source_id = st.secrets["DATA_SOURCE_ID"]

notion = Client(auth = token)



def get_text_from_title(property_data):
    title_list = property_data.get("title", [])

    if not title_list:
        return ""

    return title_list[0].get("plain_text", "")


def get_multi_select_names(property_data):
    items = property_data.get("multi_select",[])

    if not items:
        return []
    return [item["name"] for item in items]


@st.cache_data
def load_words_from_notion():

    all_results = []

    response = notion.data_sources.query(
        data_source_id=source_id
    )

    all_results.extend(response["results"])

    while response.get("has_more"):

        response = notion.data_sources.query(
            data_source_id=source_id,
            start_cursor=response["next_cursor"]
        )

        all_results.extend(response["results"])

    words = []

    for row in all_results:
        properties = row["properties"]

        word = get_text_from_title(properties.get("用語", {}))

        categories = get_multi_select_names(properties.get("種別", {}))

        if not word:
            continue

        words.append({"word": word, "categories": categories})

    return words



def add_word_to_notion(word, category):
    try:
        notion.pages.create(
            parent={"data_source_id":source_id},
            properties={
                "用語":{"title": [{"text": {"content": word}}]},
                "種別": {"multi_select": [{"name": category}]},
                "数値": {"number": 0}
            }
        )
        return True
    except Exception as e:
        st.session_state.error_message = f"登録に失敗しました: {e}"
        return False



# streamlit画面
st.title("単語登録")




#CSSでデザイン
st.markdown("""
<style>

/* 全体背景 */
[data-testid="stAppViewContainer"] {
    background-color: #f8fafc;
}

/* ボタン */
.stButton > button {
    border-radius: 12px;
    height: 50px;
    font-size: 18px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)



#初期化
words = load_words_from_notion()
all_categories = sorted(list(set(
                                 category
                                 for item in words
                                 for category in item["categories"]
                                 )
    )
)

existing_words = [
    x["word"].lower().strip()
    for x in words
]

#初期化(session_stateに保存する場所を追加)
if "form_key" not in st.session_state:
    st.session_state.form_key = 0

if "last_category" not in st.session_state:
    st.session_state.last_category = None

if "success_message" in st.session_state:
    st.success(st.session_state.success_message)
    del st.session_state.success_message
if "error_message" in st.session_state:
    st.error(st.session_state.error_message)
    del st.session_state.error_message


#selectboxのデフォルト位置を計算
options = all_categories + ["+新規入力"]

if st.session_state.last_category in options:
    default_index = options.index(st.session_state.last_category)
else:
    default_index = 0

with st.form(f"word_form_{st.session_state.form_key}"):
    new_word = st.text_input("用語")
    selected_category = st.selectbox("種別", options, index=default_index)
    new_category = ""

    if selected_category == "+新規入力":
        new_category = st.text_input("新しい種別")

    submit = st.form_submit_button("登録")


if submit:
    if new_word.lower().strip() in existing_words:
        st.session_state.error_message = (f"『{new_word}』は既に登録されています")
        st.session_state.form_key += 1
        st.rerun()
    
    else:
        if selected_category == "+新規入力":
            category_to_save = new_category.strip()
        else:
            category_to_save = selected_category
        if category_to_save == "":
            st.session_state.error_message = ("種別を選択してください")
            st.rerun()

        else:
            add_word_to_notion(new_word, category_to_save)
            st.cache_data.clear()
            st.session_state.success_message = (f"『{new_word}』を登録しました")
            st.session_state.last_category = category_to_save
            st.session_state.form_key += 1
            st.rerun()
