# GrandPrix post system

Instructions for designing @grandprix social posts with ChatGPT.

`CHATGPT.md` is the whole brief. It is replaced whenever the look changes, so read it fresh each time:

https://raw.githubusercontent.com/alymamdani3/grandprix-post-system/main/CHATGPT.md

To use it, tell ChatGPT (in a project's or a custom GPT's instructions):

> Before designing any GrandPrix post, open https://raw.githubusercontent.com/alymamdani3/grandprix-post-system/main/CHATGPT.md and follow it exactly. Tell me which version you loaded.

`assets/` holds the film grain and the GP mark in white. Photographs and partner logos are not kept here.

`tools/results_post.py` renders a session results post (top 10, normal and Kalshi) from a JSON file in `posts/`, with the fonts in `assets/fonts/`. It prints a check that the photo was not darkened. Photos stay out of this repo. Use it for results (practice, qualifying, race classifications) only; other post types follow "Post type → template" in CHATGPT.md.
