import asyncio
import os
import json
import asyncpg

def update_nodes_prompt(wf_dict, new_prompt):
    count = 0
    nodes = wf_dict.get('nodes', [])
    if isinstance(nodes, list):
        for node in nodes:
            if isinstance(node, dict) and 'data' in node and isinstance(node['data'], dict):
                if 'prompt' in node['data']:
                    node['data']['prompt'] = new_prompt
                    count += 1
            elif isinstance(node, dict) and 'prompt' in node:
                node['prompt'] = new_prompt
                count += 1
    elif isinstance(nodes, dict):
        for node_id, node in nodes.items():
            if isinstance(node, dict) and 'data' in node and isinstance(node['data'], dict):
                if 'prompt' in node['data']:
                    node['data']['prompt'] = new_prompt
                    count += 1
            elif isinstance(node, dict) and 'prompt' in node:
                node['prompt'] = new_prompt
                count += 1
    return count

async def main():
    with open('/tmp/current_prompt.txt', 'r', encoding='utf-8') as f:
        new_prompt = f.read()

    db_url = os.getenv('DATABASE_URL').replace('postgresql+asyncpg://', 'postgresql://')
    conn = await asyncpg.connect(db_url)
    try:
        # 1. Update workflows table
        rows = await conn.fetch('SELECT id, name, workflow_definition FROM workflows WHERE id IN (1, 4, 5, 6)')
        for r in rows:
            wid = r['id']
            wname = r['name']
            wf_def = r['workflow_definition']
            if isinstance(wf_def, str):
                wf_def = json.loads(wf_def)
            
            updated = update_nodes_prompt(wf_def, new_prompt)
            
            await conn.execute(
                'UPDATE workflows SET workflow_definition = $1 WHERE id = $2',
                json.dumps(wf_def), wid
            )
            print(f"Updated workflow {wid} ({wname}): {updated} node prompts updated")

        # 2. Update workflow_definitions table
        def_rows = await conn.fetch('SELECT id, workflow_id, workflow_json FROM workflow_definitions WHERE workflow_id IN (1, 4, 5, 6)')
        for dr in def_rows:
            did = dr['id']
            wid = dr['workflow_id']
            wf_json = dr['workflow_json']
            if isinstance(wf_json, str):
                wf_json = json.loads(wf_json)
            
            updated = update_nodes_prompt(wf_json, new_prompt)
            
            await conn.execute(
                'UPDATE workflow_definitions SET workflow_json = $1 WHERE id = $2',
                json.dumps(wf_json), did
            )
            print(f"Updated workflow_definitions {did} (for workflow {wid}): {updated} node prompts updated")

    finally:
        await conn.close()

if __name__ == '__main__':
    asyncio.run(main())
