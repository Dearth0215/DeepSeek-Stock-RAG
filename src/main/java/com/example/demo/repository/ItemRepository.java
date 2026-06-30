package com.example.demo.repository;

import com.example.demo.model.Item;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

@Repository
public class ItemRepository {

    private final ConcurrentHashMap<Long, Item> store = new ConcurrentHashMap<>();
    private final AtomicLong idGen = new AtomicLong(1);

    public Item save(Item item) {
        if (item.getId() == null) {
            item.setId(idGen.getAndIncrement());
        }
        store.put(item.getId(), item);
        return item;
    }

    public Item findById(Long id) {
        return store.get(id);
    }

    public Collection<Item> findAll() {
        return store.values();
    }

    public Item update(Long id, Item item) {
        if (!store.containsKey(id)) {
            return null;
        }
        item.setId(id);
        store.put(id, item);
        return item;
    }

    public boolean deleteById(Long id) {
        return store.remove(id) != null;
    }
}
