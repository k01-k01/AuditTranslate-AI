package com.example.demo_test.entity;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import java.time.LocalDateTime;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class AuditTerm {
    
    private Long id;
    
    private String chinese;
    
    private String english;
    
    private String category;
    
    private String description;
    
    private String vectorId;
    
    private LocalDateTime createdAt;
    
    private LocalDateTime updatedAt;
}
