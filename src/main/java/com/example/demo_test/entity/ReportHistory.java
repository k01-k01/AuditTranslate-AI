package com.example.demo_test.entity;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import java.time.LocalDateTime;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class ReportHistory {
    
    private Long id;
    
    private String query;
    
    private String reportContent;
    
    private Double processingTime;
    
    private LocalDateTime createdAt;
}
