package com.example.demo_test.controller;

import com.example.demo_test.entity.ReportHistory;
import com.example.demo_test.entity.TranslationHistory;
import com.example.demo_test.service.ReportService;
import com.example.demo_test.service.TranslationHistoryService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/history")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class HistoryController {
    
    private final TranslationHistoryService translationHistoryService;
    private final ReportService reportService;
    
    // ============ 翻译历史 ============
    
    @GetMapping("/translations")
    public ResponseEntity<List<TranslationHistory>> getTranslationHistory() {
        return ResponseEntity.ok(translationHistoryService.getHistory(50));
    }
    
    @DeleteMapping("/translations/{id}")
    public ResponseEntity<?> deleteTranslationHistory(@PathVariable Long id) {
        translationHistoryService.deleteHistory(id);
        return ResponseEntity.ok(Map.of("message", "删除成功"));
    }
    
    @DeleteMapping("/translations/clear")
    public ResponseEntity<?> clearTranslationHistory() {
        translationHistoryService.clearHistory();
        return ResponseEntity.ok(Map.of("message", "清空成功"));
    }
    
    // ============ 报告历史 ============
    
    @GetMapping("/reports")
    public ResponseEntity<List<ReportHistory>> getReportHistory() {
        return ResponseEntity.ok(reportService.getHistory(50));
    }
    
    @GetMapping("/reports/{id}")
    public ResponseEntity<?> getReportById(@PathVariable Long id) {
        ReportHistory report = reportService.getById(id);
        if (report == null) {
            return ResponseEntity.notFound().build();
        }
        return ResponseEntity.ok(report);
    }
    
    @DeleteMapping("/reports/{id}")
    public ResponseEntity<?> deleteReportHistory(@PathVariable Long id) {
        reportService.deleteHistory(id);
        return ResponseEntity.ok(Map.of("message", "删除成功"));
    }
    
    @DeleteMapping("/reports/clear")
    public ResponseEntity<?> clearReportHistory() {
        reportService.clearHistory();
        return ResponseEntity.ok(Map.of("message", "清空成功"));
    }
}
