# Inventory

```python
for item in await bot.inventory.get_items():
    print(item)                     # ItemStack(name, count, slot, item_id)

sword = await bot.inventory.find_item("diamond_sword")
if sword:
    await bot.inventory.equip("diamond_sword")
await bot.inventory.select_hotbar_slot(0)
```

`equip` uses Botcraft's `SetItemInHand` task (moves items between
inventory and hotbar as needed). `selected_hotbar_slot` reads the
currently held slot.

Events: `inventory_update`, `container_open`, `container_close`.
