package com.example.demo_test.service;

import com.example.demo_test.entity.TranslationHistory;
import com.example.demo_test.mapper.TranslationHistoryMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
@Slf4j
public class TranslationHistoryService {
    
    private final TranslationHistoryMapper translationHistoryMapper;
    
    public TranslationHistory save(TranslationHistory history) {
        translationHistoryMapper.insert(history);
        return history;
    }
    
    public List<TranslationHistory> getHistory(int limit) {
        return translationHistoryMapper.findAll();
    }
    
    public void deleteHistory(Long id) {
        translationHistoryMapper.deleteById(id);
    }
    
    public void clearHistory() {
        List<TranslationHistory> all = translationHistoryMapper.findAll();
        for (TranslationHistory history : all) {
            translationHistoryMapper.deleteById(history.getId());
        }
    }
}
