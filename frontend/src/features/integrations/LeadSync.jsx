import { useMemo } from "react";
import { api } from "../../api";
import { Icon } from "../../components/ui";
import { dateLabel, useResource } from "../../components/WorkspaceUI";

export function useLeadMappings() {
  const resource = useResource(api.crmMappings);
  const byLead = useMemo(() => {
    const map = new Map();
    for (const record of resource.data || []) {
      if (!map.has(record.lead_id)) map.set(record.lead_id, []);
      map.get(record.lead_id).push(record);
    }
    return map;
  }, [resource.data]);
  return { ...resource, byLead };
}

export default function LeadSync({ records = [], loading, error, onSync }) {
  if (!records.length) return <small className="m3-meta">{loading ? "Loading…" : error ? "Unavailable" : "Local lead"}</small>;
  return records.map(record=><div className="lead-sync" key={record.mapping_id}>
    <span><b>{record.crm_platform}</b> · {record.sync_status}</span>
    <small>Last sync {dateLabel(record.last_synced_at)}</small>
    <button onClick={()=>onSync(record)}><Icon name="sync" size={13}/>Sync</button>
  </div>);
}

