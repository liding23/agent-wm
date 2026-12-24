# Claude auxiliary model

This workspace can call Claude from Codex using `scripts/ask_claude.py`.
This is an auxiliary API call, not a replacement for the model running Codex
and not a new entry in the app's model picker.

- Gateway: `https://cloud.infini-ai.com/maas/v1/messages`
- Protocol: Anthropic-compatible Messages
- Verified model: `claude-sonnet-4-6`
- Authentication: `INFINI_API_KEY` environment variable, falling back to the
  machine-local `.secrets/infini_api_key` file (Git-ignored, owner-only access).
- Python standard library only; no packages to install.

From the workspace root:

```bash
python3 scripts/ask_claude.py --prompt '请分析这个方案的主要风险：……'
python3 scripts/ask_claude.py --file /absolute/path/to/prompt.txt
```

The script also accepts stdin, `--model`, `--max-tokens`, `--timeout`, and
`--json`. It sends only the supplied prompt, not the workspace or chat history.
It does not execute returned instructions or tools. Requests are not automatically
retried. Exit status 2 means the response reached the output-token limit.

In this Codex project, ask: “调用 Claude 复核这个方案”. Codex can prepare the
relevant context, run this helper, then assess and summarize its response.
Outbound access may require approval under the active environment policy.

Connection verification on 2026-11-11: `/v1/models` returned Claude model IDs;
the `claude-sonnet-4-6` Messages request returned `CONNECTION_OK` with
14 input tokens and 6 output tokens reported by the gateway. The same model
on `/v1/chat/completions` returned `404 model not support`.
Model identity is reported by the gateway; this test verifies connectivity.

Further checks on 2026-11-11 are recorded in
`configs/infini-model-availability.json`. The gateway lists 45 models. All eight
listed Claude names returned text through Messages. `claude-fable-5` returned
the model identifier `T-C-4-jy`; its underlying identity was not verified.

Native Codex model-picker integration is not configured. Responses requests
for `claude-sonnet-4-6` and `claude-sonnet-5-5` returned 404 (model not supported).
`claude-opus-5-5` returned 403: "Claude Responses capability is not enabled for
this user". The provider must enable the required capability before native
integration can be tested for streaming, tools and conversation continuation.
The installed desktop application states that changing the default provider
affects new chats and existing chats retain their provider. Adding a catalog
alone does not enable switching an existing OpenAI chat to Claude.

Never commit credentials. To rotate the key, replace the local secret or set
`INFINI_API_KEY`; never put it in prompt files or this document.
