"""Recommendations and AI context text (same as NRMS notebook)."""

RECOMMENDATIONS = {
    "rangeland": {
        "Very Low": {
            "pastoral": "Reduce grazing immediately; move livestock; destock non-productive animals; seek emergency support.",
            "expert": "Trigger drought/degradation alerts; recommend emergency destocking; identify restoration sites.",
            "policy": "Declare high-risk status; mobilize emergency relief; enforce grazing restrictions.",
        },
        "Low": {
            "pastoral": "Practice controlled grazing and avoid continuous use; begin early destocking or herd adjustment; protect recovering areas from grazing.",
            "expert": "Intensify monitoring frequency; advise early interventions such as rotational grazing and water-point management; map hotspots likely to deteriorate further.",
            "policy": "Support early-warning dissemination; allocate funds for preventive actions rather than emergency aid; strengthen community-based grazing governance.",
        },
        "Moderate": {
            "pastoral": "Maintain planned grazing; avoid herd expansion; protect key reserves.",
            "expert": "Continue routine monitoring; provide technical advice; support adaptive grazing.",
            "policy": "Invest in capacity building; support community grazing institutions.",
        },
        "High": {
            "pastoral": "Sustain good practices; use rangeland strategically; avoid uncontrolled growth.",
            "expert": "Document best practices; monitor for early decline.",
            "policy": "Incentivize sustainable management; scale up successful models.",
        },
        "Very High": {
            "pastoral": "Use as strategic reserve; maintain traditional conservation rules.",
            "expert": "Use as reference benchmark; promote ecosystem service valuation.",
            "policy": "Designate for conservation; invest in long-term sustainability.",
        },
    },
    "climate": {
        "Very Low": {
            "pastoral": "Urgent destocking; move to drought refuges; seek emergency water and feed.",
            "expert": "Declare severe drought; guide emergency response.",
            "policy": "Declare emergency; mobilize contingency funds; coordinate humanitarian response.",
        },
        "Low": {
            "pastoral": "Start early destocking or herd restructuring; plan mobility routes and alternative grazing areas; prioritize core breeding animals.",
            "expert": "Issue early drought warnings; recommend early destocking and feed strategies; intensify climate and vegetation monitoring.",
            "policy": "Release early-action financing; support market access for destocking; prepare emergency water and feed logistics.",
        },
        "Moderate": {
            "pastoral": "Apply adaptive grazing; begin preparedness; avoid herd expansion.",
            "expert": "Monitor rainfall and temperature anomalies.",
            "policy": "Activate climate watch; ensure contingency plans are updated.",
        },
        "High": {
            "pastoral": "Normal grazing; avoid concentration near water points.",
            "expert": "Continue seasonal monitoring; advise against rapid herd growth.",
            "policy": "Maintain routine NRMS reporting; strengthen early-warning systems.",
        },
        "Very High": {
            "pastoral": "Continue normal seasonal grazing; protect dry-season reserves.",
            "expert": "Document climate-responsive practices; use as baseline reference.",
            "policy": "Invest in resilience-building.",
        },
    },
    "livestock": {
        "Very Low": {
            "pastoral": "Potential to increase herd carefully if forage allows.",
            "expert": "Assess forage availability before recommending increases.",
            "policy": "Support livelihood diversification.",
        },
        "Low": {
            "pastoral": "Potential to increase herd carefully if forage allows.",
            "expert": "Assess forage availability; monitor vegetation response.",
            "policy": "Support livelihood diversification.",
        },
        "Moderate": {
            "pastoral": "Maintain current herd size; avoid growth.",
            "expert": "Monitor vegetation response to current stocking.",
            "policy": "Support productivity and rangeland management.",
        },
        "High": {
            "pastoral": "Begin gradual herd reduction; sell non-productive animals.",
            "expert": "Advise herd restructuring; apply stocking rate analysis.",
            "policy": "Incentivize destocking through market support.",
        },
        "Very High": {
            "pastoral": "Urgent destocking required; redistribute herds.",
            "expert": "Apply strict stocking rate-based management.",
            "policy": "Enforce stocking limits; provide market access for destocking.",
        },
    },
}

# Layer-specific operational guidance supplied for the condition reports.  These
# entries supplement the original rangeland, climate, and livestock guidance.
RECOMMENDATIONS.update({

    "Rangeland Health": {
        "Very Low": {
            "pastoral": "Reduce grazing pressure immediately; move livestock to alternative grazing areas or dry-season reserves; prioritize core breeding stock; destock non-productive animals; seek emergency water, feed, or mobility support.",
            "expert": "Trigger drought and rangeland degradation alerts; recommend emergency responses such as destocking, feed supplementation, and water trucking; identify restoration priority sites and causes of degradation.",
            "policy": "Declare high-risk or alert status where degradation is widespread; mobilize emergency relief, drought financing, and contingency funds; enforce grazing restrictions and protect remaining key resource areas."
        },
        "Low": {
            "pastoral": "Practice controlled grazing and avoid continuous use; begin early destocking or herd adjustment; protect recovering areas from grazing.",
            "expert": "Intensify monitoring frequency; advise on early intervention measures such as rotational grazing and water-point management; map hotspots likely to deteriorate further.",
            "policy": "Support early-warning dissemination; allocate funds for preventive actions rather than emergency aid; strengthen community-based grazing governance."
        },
        "Moderate": {
            "pastoral": "Maintain planned grazing and seasonal movement; avoid herd expansion beyond carrying capacity; protect key grazing reserves and water points.",
            "expert": "Continue routine monitoring and trend analysis; provide technical advice on improving productivity without increasing pressure; support adaptive grazing plans.",
            "policy": "Invest in capacity building and extension services; support community institutions managing grazing and water; integrate rangeland status into local development planning."
        },
        "High": {
            "pastoral": "Sustain good grazing practices; use rangeland strategically during productive seasons; avoid overconfidence and uncontrolled herd growth.",
            "expert": "Document best practices and success stories; support optimization of grazing systems; monitor for early signs of decline.",
            "policy": "Incentivize sustainable rangeland management; scale up successful local models; align livestock development with ecological limits."
        },
        "Very High": {
            "pastoral": "Use rangeland as a strategic reserve; maintain traditional rules and conservation practices; avoid unnecessary expansion of livestock numbers.",
            "expert": "Design long-term resilience and climate adaptation strategies; use sites as reference benchmarks; promote ecosystem service valuation.",
            "policy": "Designate areas for conservation, drought reserves, or learning sites; invest in long-term sustainability rather than short-term exploitation; mainstream rangeland health into national climate and land-use policy."
        }
    },

    "Vegetation": {
        "Very Low": {
            "pastoral": "Reduce grazing immediately; move herds; protect remaining vegetation.",
            "expert": "Trigger drought alerts; recommend destocking; plan restoration.",
            "policy": "Activate emergency response; fund feed and water support."
        },
        "Low": {
            "pastoral": "Use controlled grazing and avoid continuous use of the remaining vegetation.",
            "expert": "Intensify monitoring and advise early interventions.",
            "policy": "Support early-warning dissemination and preventive actions."
        },
        "Moderate": {
            "pastoral": "Maintain seasonal grazing and avoid herd growth beyond available forage capacity.",
            "expert": "Monitor trends and refine grazing plans.",
            "policy": "Strengthen community grazing institutions."
        },
        "High": {
            "pastoral": "Use vegetation strategically during productive seasons and maintain sustainable grazing practices.",
            "expert": "Document good practices and monitor for early signs of decline.",
            "policy": "Incentivize sustainable rangeland and vegetation management."
        },
        "Very High": {
            "pastoral": "Conserve the area as a strategic or dry-season grazing reserve.",
            "expert": "Use the area as a reference site and monitor long-term vegetation conditions.",
            "policy": "Designate conservation, drought reserve, or learning areas."
        }
    },

    "Soil Health": {
        "Very Low": {
            "pastoral": "Avoid grazing; respect area closures; use alternative grazing or mobility options.",
            "expert": "Design rehabilitation and recovery plans; monitor soil recovery indicators; advise on long-term land-use changes where necessary.",
            "policy": "Enforce area closure and protection; fund large-scale rehabilitation; integrate soil recovery into climate adaptation policy."
        },
        "Low": {
            "pastoral": "Reduce grazing intensity; rest affected areas where possible; avoid wet-season use.",
            "expert": "Recommend soil restoration and rehabilitation measures; prioritize sites for intervention; guide grazing reduction strategies.",
            "policy": "Allocate funds for restoration; enforce grazing controls where necessary; support rehabilitation programs."
        },
        "Moderate": {
            "pastoral": "Apply controlled grazing; avoid grazing during wet seasons; reduce trampling pressure.",
            "expert": "Identify soil constraints such as compaction or moisture loss; recommend corrective practices; monitor trends closely.",
            "policy": "Support soil-sensitive land management; integrate soil risk into local planning; strengthen extension services."
        },
        "High": {
            "pastoral": "Continue grazing with seasonal control; avoid livestock concentration around water points.",
            "expert": "Maintain routine soil and vegetation monitoring; provide advisory support on trampling management.",
            "policy": "Support sustainable grazing incentives; prevent damaging land-use conversion or overdevelopment."
        },
        "Very High": {
            "pastoral": "Maintain current grazing practices; avoid unnecessary trampling, especially during wet periods; protect the area as a strategic resource.",
            "expert": "Use the area as a benchmark for healthy soil conditions; monitor to detect early changes; document best management practices.",
            "policy": "Promote the area as a sustainability model; invest in long-term conservation; integrate soil health into land-use planning."
        }
    },

    "Water Availability": {
        "Very Low": {
            "pastoral": "Move livestock or seek alternative water sources; prioritize emergency water access where necessary.",
            "expert": "Assess water availability and recommend emergency water supply or rehabilitation of critical water sources.",
            "policy": "Mobilize emergency water support and invest in strategic short-term and long-term water infrastructure."
        },
        "Low": {
            "pastoral": "Plan livestock mobility toward alternative water sources and reduce pressure on limited water points.",
            "expert": "Assess water access and livestock pressure; recommend early interventions and emergency supply where necessary.",
            "policy": "Prioritize repair and expansion of strategic water infrastructure and strengthen drought preparedness."
        },
        "Moderate": {
            "pastoral": "Plan grazing and livestock movement around available water points and avoid excessive concentration.",
            "expert": "Monitor livestock concentration and water availability; identify areas at risk of seasonal shortages.",
            "policy": "Regulate water development and integrate water availability into rangeland management planning."
        },
        "High": {
            "pastoral": "Avoid overuse around water points and maintain balanced livestock distribution.",
            "expert": "Advise spatial grazing distribution and monitor pressure around major water sources.",
            "policy": "Promote sustainable water-point management and control unplanned settlement and water expansion."
        },
        "Very High": {
            "pastoral": "Maintain responsible water use and avoid unnecessary livestock concentration around water points.",
            "expert": "Use the area as a reference for sustainable water management and continue seasonal monitoring.",
            "policy": "Protect strategic water resources and support long-term sustainable water management."
        }
    },

    "Climate": {
        "Very Low": {
            "pastoral": "Urgently reduce livestock pressure and redistribute herds; move livestock to designated drought refuges; seek emergency water and feed support.",
            "expert": "Identify severe drought conditions; guide emergency response and targeting; identify post-drought recovery priorities.",
            "policy": "Declare drought or emergency status where appropriate; mobilize contingency funds and relief programs; coordinate humanitarian and resilience responses."
        },
        "Low": {
            "pastoral": "Start early destocking or herd restructuring; plan mobility routes and alternative grazing areas; prioritize core breeding animals.",
            "expert": "Issue early drought warnings; recommend early destocking and feed strategies; intensify climate and vegetation monitoring.",
            "policy": "Release early-action financing; support market access for destocking; prepare emergency water and feed logistics."
        },
        "Moderate": {
            "pastoral": "Apply adaptive grazing and mobility; prepare for possible dry spells; avoid unnecessary herd expansion.",
            "expert": "Increase advisory engagement with communities; monitor rainfall distribution and temperature anomalies; prepare early-warning briefs.",
            "policy": "Activate climate watch status; ensure contingency plans are updated; align development plans with climate variability."
        },
        "High": {
            "pastoral": "Continue normal grazing while maintaining good livestock distribution; avoid concentration near water points; follow traditional seasonal rules.",
            "expert": "Continue seasonal monitoring; advise caution against rapid herd growth; update short-term climate outlooks.",
            "policy": "Maintain routine NRMS reporting; strengthen early-warning dissemination systems; support community-based climate preparedness."
        },
        "Very High": {
            "pastoral": "Continue normal seasonal grazing and mobility; maintain herd size; avoid herd expansion despite favorable conditions; protect dry-season grazing reserves.",
            "expert": "Document climate-responsive grazing practices; maintain routine monitoring and forecasting; use this period as a baseline or reference condition.",
            "policy": "No emergency action is required; invest in resilience-building and preparedness programs; avoid policies that encourage unsustainable herd expansion."
        }
    },

    "Livestock": {
        "Very Low": {
            "pastoral": "Potential exists to increase livestock carefully, but first confirm that forage and water availability can support additional animals.",
            "expert": "Assess forage availability, carrying capacity, water access, and ecosystem response before recommending livestock increases.",
            "policy": "Support livelihood diversification and productivity improvements while avoiding incentives that encourage unsustainable stocking."
        },
        "Low": {
            "pastoral": "Potential exists for careful livestock increase if forage and water conditions remain sufficient.",
            "expert": "Assess forage availability and monitor vegetation response before recommending changes in herd size.",
            "policy": "Support livelihood diversification and sustainable livestock productivity."
        },
        "Moderate": {
            "pastoral": "Maintain the current herd size and adjust gradually based on forage and water availability.",
            "expert": "Monitor vegetation response, forage availability, and livestock pressure.",
            "policy": "Support sustainable livestock productivity and improved herd management."
        },
        "High": {
            "pastoral": "Consider gradual herd reduction or redistribution to reduce pressure on grazing and water resources.",
            "expert": "Advise herd restructuring and assess stocking rates against available forage and carrying capacity.",
            "policy": "Support voluntary destocking measures and sustainable livestock management programs."
        },
        "Very High": {
            "pastoral": "Urgently reduce or redistribute livestock where grazing pressure exceeds available resources; prioritize sustainable stocking levels.",
            "expert": "Assess stocking rates against carrying capacity and recommend herd restructuring, redistribution, or destocking where necessary.",
            "policy": "Support enforcement of sustainable stocking limits and implement measures to reduce excessive grazing pressure."
        }
    }

})

def get_recommendation(layer_key: str, label: str) -> dict:
    key_aliases = {
        "rangeland": "Rangeland Health",
        "vegetation": "Vegetation",
        "soil": "Soil Health",
        "water": "Water Availability",
        "climate": "Climate",
        "livestock": "Livestock",
    }
    rec = RECOMMENDATIONS.get(key_aliases.get(layer_key, layer_key), {})
    if layer_key == "encroachment":
        label_map = {
            "None": "Very High",
            "Low": "High",
            "Moderate": "Moderate",
            "High": "Low",
            "Severe": "Very Low",
            "Maximum": "Very Low",
        }
        label = label_map.get(label, label)
    return rec.get(label, {})


def build_ai_context(result: dict) -> str:
    """Build AI context from either shapefile or database result format."""
    if "error" in result:
        return f'Error: {result["error"]}'
    
    source = result.get("source", "shapefile_zonal")
    obs_date = result.get("obs_date", "")
    
    lines = [
        f'AREA: {result["area"]}',
        f'REGION: {result.get("region_display", "")}',
        f'ADMIN LEVEL: {result.get("admin_level", "")}',
        f'SOURCE: {source}',
    ]
    if obs_date:
        lines.append(f'OBS DATE: {obs_date}')
    lines.extend(["", "=== LAYER RESULTS ==="])
    
    for lk, data in result["layers"].items():
        lines.append("")
        nm = lk.upper().replace("_", " ")
        if "error" in data:
            lines.append(f"[{nm}]: ERROR — {data['error']}")
            continue
        
        lines.append(f"[{nm}]")
        
        # Handle shapefile format (has mean, min, max, label, description)
        if "mean" in data:
            lines.append(f'  Value: {data["mean"]} (range {data["min"]}–{data["max"]})')
            lines.append(f'  Condition: {data["label"]} — {data["description"]}')
            rec = get_recommendation(lk, data["label"])
        # Handle database format (has mean_value, min_value, max_value, label, description)
        elif "mean_value" in data:
            mean_val = data.get("mean_value")
            min_val = data.get("min_value")
            max_val = data.get("max_value")
            lines.append(f'  Value: {mean_val} (range {min_val}–{max_val})')
            label = data.get("label", "Unknown")
            desc = data.get("description", "")
            lines.append(f'  Condition: {label} — {desc}')
            rec = get_recommendation(lk, label)
        # Handle database aggregated format (has mean, min, max from aggregate_stats_for_area)
        elif "mean" in data and "label" not in data:
            # This is raw aggregated data without classification
            mean_val = data.get("mean")
            min_val = data.get("min")
            max_val = data.get("max")
            lines.append(f'  Value: {mean_val} (range {min_val}–{max_val})')
            # Try to classify
            from app.layers import LAYER_CLASSIFY, LAYER_DESCRIBE
            classify_fn = LAYER_CLASSIFY.get(lk)
            if classify_fn and mean_val is not None:
                score, label, color = classify_fn(float(mean_val))
                desc = LAYER_DESCRIBE.get(lk, {}).get(score, "")
                lines.append(f'  Condition: {label} — {desc}')
                rec = get_recommendation(lk, label)
            else:
                rec = {}
        # Handle categorical data
        elif "classes" in data:
            lines.append(f'  Type: Categorical (Land Cover)')
            lines.append(f'  Total Pixels: {data.get("total_pixels", 0)}')
            lines.append(f'  Indicator: {data.get("indicator", "unknown")}')
            for cls in data["classes"]:
                pct = cls.get("percentage", 0)
                lines.append(f'    Class {cls["class_value"]}: {cls["pixel_count"]} pixels ({pct:.1f}%)')
            rec = {}
        else:
            lines.append(f'  Data: {data}')
            rec = {}
        
        if rec:
            if rec.get("pastoral"):
                lines.append(f'  → Pastoralists: {rec["pastoral"]}')
            if rec.get("expert"):
                lines.append(f'  → Experts:      {rec["expert"]}')
            if rec.get("policy"):
                lines.append(f'  → Policy:       {rec["policy"]}')
    
    return "\n".join(lines)
