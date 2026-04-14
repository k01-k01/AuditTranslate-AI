package com.example.demo_test.entity;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import java.time.LocalDateTime;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class TranslationHistory {
    
    private Long id;
    
    private String sourceText;
    
    private String translatedText;
    
    private String sourceLanguage;
    
    private String targetLanguage;
    
    private String translationType;
    
    private String context;
    
    private String userFeedback;
    
    private String feedbackComment;
    
    private LocalDateTime createdAt;
}
