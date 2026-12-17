"""Build references from this turn's retrieved passages and completed tool calls."""
import json
import re

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def document_label(metadata, content=""):
    # The metadata catalogue can point to a different PDF or text mirror.
    # Use the actual indexed file, including any suffix such as " (1)".
    source = metadata.get("source") or metadata.get("source_id") or ""
    filename = str(source).replace("\\", "/").split("/")[-1]
    title = metadata.get("title")
    parts = []
    if title and title not in ("(anonymous)", "(unspecified)", filename):
        parts.append(title)
    if filename:
        parts.append(f"`{filename}`")
    if metadata.get("document_id"):
        parts.append(metadata["document_id"])
    if metadata.get("version"):
        parts.append(f"v{metadata['version']}")

    page = metadata.get("page_label")
    if page in (None, "") and str(metadata.get("page", "")).isdigit():
        page = int(metadata["page"]) + 1
    if page not in (None, ""):
        location = f"p. {page}"
        if metadata.get("total_pages"):
            location += f" of {metadata['total_pages']}"
        parts.append(location)
    elif metadata.get("record_index") is not None:
        parts.append(f"Record index {metadata['record_index']}")
        # JSON records are indexed as key/value lines. Some chunks start
        # mid-record, so only include identifiers present in this passage.
        for key, value in re.findall(
            r"^(claim_id|policy_number|document_id|key):[ \t]*([\w.-]+)$", content, re.MULTILINE
        ):
            parts.append(f"`{key}={value}`")
    elif filename.lower().endswith(".pdf"):
        parts.append("Page unavailable")
    elif filename.lower().endswith(".txt"):
        parts.append("Unpaginated text")
    return " · ".join(parts) or "Untitled document"


def cite_answer(answer, documents):
    # Only the model selects passages. Resolve titles and pages locally.
    references = {}

    def resolve(match):
        index = int(match[1]) - 1
        if not 0 <= index < len(documents):
            return ""
        doc = documents[index]
        label = document_label(doc.metadata, doc.page_content)
        entry = references.setdefault(label, {
            "number": len(references) + 1, "label": label, "source_indices": []
        })
        if index not in entry["source_indices"]:
            entry["source_indices"].append(index)
        return f"[{entry['number']}]"

    text = re.sub(r"\[D(\d+)\]", resolve, answer).strip()
    citations = list(references.values())
    if citations:
        text += "\n\n**References**\n\n" + "\n".join(
            f"- [{ref['number']}] {ref['label']}" for ref in citations
        )
    return text, citations


def records_consulted(messages):
    calls = {}
    records = []
    for message in messages:
        if isinstance(message, HumanMessage):
            calls.clear()
            records.clear()
        elif isinstance(message, AIMessage):
            calls.update({call["id"]: call for call in message.tool_calls})
        elif isinstance(message, ToolMessage) and message.status == "success":
            call = calls.get(message.tool_call_id)
            if not call:
                continue
            try:
                result = json.loads(message.content)
            except (TypeError, ValueError):
                continue
            if not isinstance(result, dict) or result.get("error"):
                continue
            if call["name"] == "get_claim_details" and result.get("claim_id"):
                label = f"`claims.json` · Claim {result['claim_id']}"
            elif call["name"] == "lookup_policy_coverage" and result.get("rule_id"):
                label = f"`policies.json` · Policy {call['args']['policy_number']} · Coverage rule {result['rule_id']}"
            elif call["name"] == "calculate_repair_estimate" and "total" in result:
                details = " · ".join(f"`{k}={result[k]}`" for k in
                                     ("rate_card_id", "vehicle_type", "damage_type", "severity") if result.get(k))
                label = f"`rate_card.json` · {details}"
            else:
                continue
            if label not in records:
                records.append(label)
    return records
