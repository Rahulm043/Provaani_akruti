import asyncio, os, json, asyncpg

async def inspect():
    db_url = os.getenv('DATABASE_URL').replace('postgresql+asyncpg://', 'postgresql://')
    conn = await asyncpg.connect(db_url)
    row = await conn.fetchrow('SELECT workflow_definition FROM workflows WHERE id = 5')
    wf = json.loads(row['workflow_definition']) if isinstance(row['workflow_definition'], str) else row['workflow_definition']
    print('Top keys:', list(wf.keys()))
    if 'nodes' in wf:
        nodes = wf['nodes']
        print('nodes type:', type(nodes))
        if isinstance(nodes, dict):
            for k, v in list(nodes.items())[:3]:
                print('node key:', k, 'node val keys:', list(v.keys()) if isinstance(v, dict) else type(v))
                if isinstance(v, dict) and 'data' in v:
                    print('node data keys:', list(v['data'].keys()))
                    if 'prompt' in v['data']:
                        print('found prompt in v[data]! length:', len(v['data']['prompt']))
        elif isinstance(nodes, list):
            for idx, n in enumerate(nodes[:3]):
                print('node idx:', idx, 'keys:', list(n.keys()) if isinstance(n, dict) else type(n))
                if isinstance(n, dict) and 'data' in n:
                    print('node data keys:', list(n['data'].keys()))
    await conn.close()

if __name__ == '__main__':
    asyncio.run(inspect())
