package com.example.demo_test.mapper;

import com.example.demo_test.entity.TranslationHistory;
import org.apache.ibatis.annotations.Mapper;
import java.util.List;

@Mapper
public interface TranslationHistoryMapper {
    List<TranslationHistory> findAll();
    TranslationHistory findById(Long id);
    void insert(TranslationHistory translationHistory);
    void update(TranslationHistory translationHistory);
    void deleteById(Long id);
}
