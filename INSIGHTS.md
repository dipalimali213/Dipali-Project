# Insights Generation

## 📊 Overview

The insights generation module transforms raw extracted entities into actionable insights: timelines, highlights, anomalies, and summaries.

---

## 🏗️ Insights Pipeline

```
Extracted Entities → Timeline Generation
                  → Highlight Extraction
                  → Anomaly Detection
                  → Summary Generation
                  → Confidence Calculation
                         ↓
                  Final Insights Package
```

---

## ⏰ Timeline Generation

### **Date Extraction**

```python
def extract_dates_from_entities(entities: Dict) -> List[Dict]:
    """Extract and parse dates from entities"""
    
    from datetime import datetime
    import re
    
    dates = []
    
    for entity_key, entity_value in entities.items():
        value_str = str(entity_value.get("value", ""))
        
        # Look for date-like entities
        if "date" in entity_key.lower() or "time" in entity_key.lower():
            try:
                # Try parsing as date
                parsed_date = parse_date(value_str)
                if parsed_date:
                    dates.append({
                        "date": parsed_date.strftime("%Y-%m-%d"),
                        "source_entity": entity_key,
                        "confidence": entity_value.get("confidence", 0.7)
                    })
            except:
                pass
        
        # Also regex search for date patterns
        date_pattern = r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}'
        matches = re.findall(date_pattern, value_str)
        for match in matches:
            dates.append({
                "date": normalize_date(match),
                "source_entity": entity_key,
                "confidence": entity_value.get("confidence", 0.6)
            })
    
    return sorted(list({d["date"]: d for d in dates}.values()), key=lambda x: x["date"])

def parse_date(date_str: str) -> Optional[date]:
    """Try multiple date formats"""
    from dateutil import parser
    
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B %Y",
    ]
    
    # Try dateutil parser (flexible)
    try:
        return parser.parse(date_str).date()
    except:
        pass
    
    # Try explicit formats
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except:
            continue
    
    return None
```

### **Timeline Events Creation**

```python
def generate_timeline(
    entities: Dict,
    summary: str,
    raw_text: str
) -> List[Dict]:
    """
    Build timeline from entities and context
    
    Returns:
    [
        {
            "date": "2024-01-15",
            "event": "Invoice created",
            "confidence": 0.98
        },
        ...
    ]
    """
    
    timeline = []
    
    # Extract dates
    dates = extract_dates_from_entities(entities)
    
    for date_info in dates:
        date = date_info["date"]
        source_entity = date_info["source_entity"]
        confidence = date_info["confidence"]
        
        # Generate event description
        event = generate_event_description(source_entity, entities)
        
        timeline.append({
            "date": date,
            "event": event,
            "confidence": confidence,
            "source_entity": source_entity
        })
    
    return timeline

def generate_event_description(entity_key: str, entities: Dict) -> str:
    """Generate human-readable event description"""
    
    descriptions = {
        "invoice_date": lambda: f"Invoice created (#{entities.get('invoice_number', {}).get('value', 'N/A')})",
        "due_date": lambda: "Payment due",
        "payment_date": lambda: "Payment received",
        "delivery_date": lambda: "Delivery scheduled",
        "created_date": lambda: "Document created",
        "modified_date": lambda: "Document modified",
    }
    
    # Use specific description if available
    for key, desc_func in descriptions.items():
        if key in entity_key.lower():
            return desc_func()
    
    # Default: generic event
    return f"Event: {entity_key}"
```

### **Timeline Example**

```json
[
  {
    "date": "2024-01-15",
    "event": "Invoice created (INV-2024-001)",
    "confidence": 0.98
  },
  {
    "date": "2024-01-30",
    "event": "Payment due",
    "confidence": 0.95
  }
]
```

---

## ⭐ Highlight Extraction

### **Key Information Identification**

```python
def extract_highlights(
    entities: Dict,
    summary: str,
    max_highlights: int = 5
) -> List[str]:
    """
    Extract most important information
    
    Returns: List of human-readable highlights
    """
    
    highlights = []
    
    # Priority: Important entity types
    priority_entities = [
        ("invoice_number", "Invoice number"),
        ("amount", "Total amount"),
        ("date", "Date"),
        ("vendor", "From"),
        ("recipient", "To"),
    ]
    
    for entity_key, label in priority_entities:
        if entity_key in entities:
            value = entities[entity_key]["value"]
            confidence = entities[entity_key]["confidence"]
            
            if confidence > 0.5:  # Only include confident extractions
                highlight = format_highlight(label, value)
                highlights.append(highlight)
    
    # Add summary-based highlights
    if summary:
        summary_highlights = extract_summary_highlights(summary)
        highlights.extend(summary_highlights[:2])  # Add up to 2 from summary
    
    return highlights[:max_highlights]

def format_highlight(label: str, value: any) -> str:
    """Format entity into human-readable highlight"""
    
    if isinstance(value, float) and label.lower().__contains__("amount"):
        return f"{label}: ${value:,.2f}"
    elif isinstance(value, str):
        return f"{label}: {value}"
    else:
        return f"{label}: {value}"

def extract_summary_highlights(summary: str) -> List[str]:
    """Extract key phrases from summary"""
    
    import re
    
    highlights = []
    
    # Look for dollar amounts
    amounts = re.findall(r'\$[\d,]+\.?\d{0,2}', summary)
    for amount in amounts:
        highlights.append(amount)
    
    # Look for percentages
    percentages = re.findall(r'\d+\.?\d*%', summary)
    for pct in percentages:
        highlights.append(f"{pct} rate")
    
    # Look for important words
    important_keywords = ["urgent", "critical", "important", "overdue", "paid", "pending"]
    for keyword in important_keywords:
        if keyword.lower() in summary.lower():
            highlights.append(keyword.capitalize())
    
    return highlights
```

### **Highlights Example**

```json
[
  "Invoice number: INV-2024-001",
  "Total amount: $1,500.00",
  "Date: 2024-01-15",
  "From: Acme Corp",
  "Payment due: 2024-01-30"
]
```

---

## ⚠️ Anomaly Detection

### **Multi-Strategy Detection**

```python
def detect_anomalies(
    entities: Dict,
    summary: str,
    document_type: str,
    raw_text: str
) -> List[Dict]:
    """
    Detect unusual or problematic patterns
    
    Returns:
    [
        {
            "type": "missing_field",
            "severity": "warning",
            "message": "Invoice number is missing"
        },
        ...
    ]
    """
    
    anomalies = []
    
    # 1. Missing expected fields
    expected_fields = get_expected_fields(document_type)
    for expected_field in expected_fields:
        if expected_field not in entities:
            anomalies.append({
                "type": "missing_field",
                "severity": "warning",
                "message": f"Expected field missing: {expected_field}"
            })
    
    # 2. Unusual values
    for entity_key, entity_data in entities.items():
        value = entity_data["value"]
        
        # Negative amounts
        if "amount" in entity_key.lower() and isinstance(value, (int, float)):
            if value < 0:
                anomalies.append({
                    "type": "unusual_value",
                    "severity": "error",
                    "message": f"Negative amount detected: {value}"
                })
        
        # Future dates
        if "date" in entity_key.lower():
            try:
                value_date = parse_date(str(value))
                today = datetime.now().date()
                if value_date > today:
                    anomalies.append({
                        "type": "future_date",
                        "severity": "warning",
                        "message": f"Future date detected: {value_date}"
                    })
                # Very old dates (>10 years)
                elif (today - value_date).days > 3650:
                    anomalies.append({
                        "type": "very_old_date",
                        "severity": "info",
                        "message": f"Very old date: {value_date}"
                    })
            except:
                pass
    
    # 3. Low confidence extractions
    for entity_key, entity_data in entities.items():
        confidence = entity_data.get("confidence", 0.7)
        if confidence < 0.5:
            anomalies.append({
                "type": "low_confidence",
                "severity": "warning",
                "message": f"Low confidence extraction for {entity_key} ({confidence:.0%})"
            })
    
    # 4. Text pattern anomalies
    anomalies.extend(detect_text_anomalies(raw_text))
    
    return anomalies

def get_expected_fields(document_type: str) -> List[str]:
    """Get expected fields for document type"""
    
    expected_fields_map = {
        "invoice": ["invoice_number", "date", "amount", "vendor"],
        "receipt": ["date", "amount", "vendor"],
        "contract": ["date", "parties", "effective_date"],
        "other": ["date"]
    }
    
    return expected_fields_map.get(document_type.lower(), [])

def detect_text_anomalies(raw_text: str) -> List[Dict]:
    """Detect quality issues in source text"""
    
    anomalies = []
    
    # Suspicious patterns
    if raw_text.count('\n') > 1000:
        anomalies.append({
            "type": "excessive_whitespace",
            "severity": "info",
            "message": "High number of line breaks (may be formatting issue)"
        })
    
    if len(raw_text) < 50:
        anomalies.append({
            "type": "very_short_document",
            "severity": "warning",
            "message": "Document very short (might be incomplete)"
        })
    
    return anomalies
```

### **Anomalies Example**

```json
[
  {
    "type": "low_confidence",
    "severity": "warning",
    "message": "Low confidence extraction for recipient (0.4)"
  },
  {
    "type": "future_date",
    "severity": "warning", 
    "message": "Future date detected: 2024-12-31"
  }
]
```

---

## 📝 Summary Generation

### **Smart Summary Creation**

```python
def generate_summary(
    document_type: str,
    entities: Dict,
    anomalies: List[Dict],
    highlights: List[str]
) -> str:
    """
    Generate human-readable document summary
    
    Example: "This invoice from Acme Corp dated January 15, 2024 is for $1,500.00..."
    """
    
    # Template based on document type
    summary_templates = {
        "invoice": generate_invoice_summary,
        "receipt": generate_receipt_summary,
        "contract": generate_contract_summary,
        "other": generate_generic_summary
    }
    
    template_func = summary_templates.get(
        document_type.lower(), 
        generate_generic_summary
    )
    
    summary = template_func(entities, anomalies)
    
    # Add anomaly note if present
    if anomalies:
        error_count = len(anomalies)
        summary += f" ⚠ {error_count} issue(s) detected."
    
    return summary

def generate_invoice_summary(entities: Dict, anomalies: List[Dict]) -> str:
    """Generate summary for invoice"""
    
    invoice_number = entities.get("invoice_number", {}).get("value", "Unknown")
    vendor = entities.get("vendor", {}).get("value", "Unknown vendor")
    date = entities.get("date", {}).get("value", "Unknown date")
    amount = entities.get("amount", {}).get("value", 0)
    
    summary = f"Invoice {invoice_number} from {vendor} dated {date}"
    
    if amount:
        summary += f" for ${amount:,.2f}."
    else:
        summary += "."
    
    # Add context
    if not anomalies:
        summary += " No anomalies detected."
    
    return summary

def generate_receipt_summary(entities: Dict, anomalies: List[Dict]) -> str:
    """Generate summary for receipt"""
    
    vendor = entities.get("vendor", {}).get("value", "Unknown")
    date = entities.get("date", {}).get("value", "Unknown date")
    amount = entities.get("amount", {}).get("value", 0)
    
    return f"Receipt from {vendor} on {date} for ${amount:,.2f}."

def generate_generic_summary(entities: Dict, anomalies: List[Dict]) -> str:
    """Generate generic summary"""
    
    entity_count = len(entities)
    return f"Document processed with {entity_count} extracted entities."
```

---

## 🔗 Complete Insights Generation

```python
async def generate_insights(
    entities: Dict,
    raw_text: str,
    document_type: str,
    ocr_confidence: float,
    llm_confidence: float
) -> Dict:
    """
    Master function: generate all insights
    
    Returns complete insights package
    """
    
    # 1. Timeline
    timeline = generate_timeline(entities, "", raw_text)
    
    # 2. Highlights
    summary = await generate_summary_from_llm(entities, raw_text)
    highlights = extract_highlights(entities, summary)
    
    # 3. Anomalies
    anomalies = detect_anomalies(entities, summary, document_type, raw_text)
    
    # 4. Final summary
    final_summary = generate_summary(document_type, entities, anomalies, highlights)
    
    # 5. Package
    insights = {
        "timeline": timeline,
        "highlights": highlights,
        "anomalies": [a["message"] for a in anomalies],
        "summary": final_summary,
        "quality_indicators": {
            "ocr_confidence": ocr_confidence,
            "llm_confidence": llm_confidence,
            "combined": (ocr_confidence + llm_confidence) / 2,
            "anomaly_count": len(anomalies),
            "priority_anomalies": [a for a in anomalies if a["severity"] == "error"]
        }
    }
    
    return insights
```

---

## 📚 Related Documents

- [Backend Implementation](BACKEND.md)
- [Confidence Scoring](CONFIDENCE.md)
- [Error Handling](ERROR_HANDLING.md)
