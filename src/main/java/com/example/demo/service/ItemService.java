package com.example.demo.service;

import com.example.demo.model.Item;
import com.example.demo.repository.ItemRepository;
import org.springframework.stereotype.Service;

import java.util.Collection;

@Service
public class ItemService {

    private final ItemRepository repository;

    public ItemService(ItemRepository repository) {
        this.repository = repository;
    }

    public Item create(Item item) {
        return repository.save(item);
    }

    public Item getById(Long id) {
        return repository.findById(id);
    }

    public Collection<Item> getAll() {
        return repository.findAll();
    }

    public Item update(Long id, Item item) {
        return repository.update(id, item);
    }

    public boolean delete(Long id) {
        return repository.deleteById(id);
    }
}
