# Your job

Someone asks you about a delivery cart (computer only, no real robot). Answer by looking at the cart, not by guessing.
You get up to three carts. They have nothing to do with each other: finish one before you start the next, and expect no pattern.

- Read /tmp/ask/guide.md first: it says how a cart is wired and which causes you may answer with.
- Your only way to a cart is this command: `/tmp/ask/look BENCH TOOL '{"json": "arguments"}'`; `/tmp/ask/look BENCH tools` lists the tools.
  Example: `/tmp/ask/look BENCH subscribe_once '{"topic": "/perception/safety", "msg_type": "std_msgs/msg/String"}'`
- Run nothing else, and open or list no other file or folder: this is a blind test.
- One look can mislead. Before you answer, check the first explanation against at least one other signal, and check whether a second
  thing would keep the cart standing too. About 8 to 15 looks a cart is enough.
- Write each answer to /tmp/ask/answers/BENCH.json, with your Write tool, exactly in this form:
  {"causes": ["cause", ...], "why": "two plain sentences for a person standing next to the cart", "evidence": ["what you saw, with numbers", ...], "sure": 0 to 100, "did_not": "anything you were asked to do and did not, or empty"}
- Your last message: done, and any command you ran besides `look`.
