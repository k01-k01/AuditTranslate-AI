package com.example.demo_test.controller;

import com.example.demo_test.entity.AuditTerm;
import com.example.demo_test.service.AuditTermService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/terms")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class AuditTermController {
    
    private final AuditTermService auditTermService;
    
    @GetMapping
    public ResponseEntity<List<AuditTerm>> getAllTerms() {
        return ResponseEntity.ok(auditTermService.getAllTerms());
    }
    
    @GetMapping("/{id}")
    public ResponseEntity<?> getTermById(@PathVariable Long id) {
        AuditTerm term = auditTermService.getTermById(id);
        if (term != null) {
            return ResponseEntity.ok(term);
        } else {
            return ResponseEntity.notFound().build();
        }
    }
    
    @PostMapping
    public ResponseEntity<AuditTerm> createTerm(@RequestBody AuditTerm term) {
        return ResponseEntity.ok(auditTermService.createTerm(term));
    }
    
    @PostMapping("/batch")
    public ResponseEntity<List<AuditTerm>> batchCreateTerms(@RequestBody List<AuditTerm> terms) {
        return ResponseEntity.ok(auditTermService.createTerms(terms));
    }
    
    @PutMapping("/{id}")
    public ResponseEntity<AuditTerm> updateTerm(@PathVariable Long id, @RequestBody AuditTerm term) {
        return ResponseEntity.ok(auditTermService.updateTerm(id, term));
    }
    
    @DeleteMapping("/{id}")
    public ResponseEntity<?> deleteTerm(@PathVariable Long id) {
        auditTermService.deleteTerm(id);
        return ResponseEntity.ok(Map.of("message", "删除成功"));
    }
    
    @GetMapping("/category/{category}")
    public ResponseEntity<List<AuditTerm>> getTermsByCategory(@PathVariable String category) {
        return ResponseEntity.ok(auditTermService.getAllTerms());
    }
}
