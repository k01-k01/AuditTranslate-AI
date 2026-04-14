package com.example.demo_test.controller;

import com.example.demo_test.service.TranslationService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.Map;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class TranslationController {
    
    private final TranslationService translationService;
    
    @PostMapping("/translate")
    public ResponseEntity<Map<String, Object>> translate(@RequestBody Map<String, String> request) {
        String text = request.get("text");
        String direction = request.get("direction");
        
        if (text == null || text.trim().isEmpty()) {
            return ResponseEntity.badRequest().body(Map.of("success", false, "error", "翻译文本不能为空"));
        }
        
        if (direction == null) {
            direction = "zh2en";
        }
        
        Map<String, Object> result = translationService.translate(text, direction);
        return ResponseEntity.ok(result);
    }
    
    @GetMapping("/history")
    public ResponseEntity<?> getHistory() {
        return ResponseEntity.ok(translationService.getHistory(50));
    }
    
    @DeleteMapping("/history/{id}")
    public ResponseEntity<?> deleteHistory(@PathVariable Long id) {
        translationService.deleteHistory(id);
        return ResponseEntity.ok(Map.of("message", "删除成功"));
    }
    
    @DeleteMapping("/history/clear")
    public ResponseEntity<?> clearHistory() {
        translationService.clearHistory();
        return ResponseEntity.ok(Map.of("message", "清空成功"));
    }
}
