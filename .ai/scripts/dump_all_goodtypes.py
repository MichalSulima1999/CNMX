with open('Data/logic/goodtypes.ini', 'r', encoding='cp1250') as f:
    lines = f.readlines()

curr_type = None
curr_data = {}
all_goods = {}
for line in lines:
    line = line.strip()
    if line.startswith('[goodtype]'):
        if curr_type is not None:
            all_goods[curr_type] = curr_data
        curr_data = {}
        curr_type = None
    elif line.startswith('type '):
        curr_type = int(line.split()[1])
    elif line:
        parts = line.split(maxsplit=1)
        if len(parts) == 2:
            curr_data[parts[0]] = parts[1]
        elif len(parts) == 1:
            curr_data[parts[0]] = ""
if curr_type is not None:
    all_goods[curr_type] = curr_data

for g in sorted(all_goods.keys()):
    d = all_goods[g]
    name = d.get("name", "?")
    lt = d.get("landscapetype", "-")
    pick = d.get("landscapeToPickup", "-")
    stor = d.get("landscapeToStore", "-")
    harv = d.get("landscapeToHarvest", "-")
    inh = d.get("isProducedInHouseFlag", "-")
    onmap = d.get("isProducedOnMapFlag", "-")
    inp = d.get("isInputGoodFlag", "-")
    print(f"G={g:2d} name={name:<18} lt={lt:<3} harv={harv:<3} pick={pick:<3} stor={stor:<3} inH={inh} onM={onmap} inP={inp}")
