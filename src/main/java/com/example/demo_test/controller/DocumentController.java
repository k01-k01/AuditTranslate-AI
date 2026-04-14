package com.example.demo_test.controller;

import com.example.demo_test.service.DocumentService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

@RestController
@RequestMapping("/api/documents")
@RequiredArgsConstructor
@Slf4j
@CrossOrigin(origins = "*")
public class DocumentController {

    private final DocumentService documentService;

    /**
     * 上传文档并向量化
     * 
     * @param files 要上传的文件列表
     * @return 上传结果
     */
    @PostMapping("/upload")
    public ResponseEntity<Map<String, Object>> uploadDocuments(@RequestParam("files") MultipartFile[] files) {
        log.info("收到文档上传请求，文件数量: {}", files.length);
        
        Map<String, Object> result = documentService.uploadDocuments(files);
        
        if (Boolean.TRUE.equals(result.get("success"))) {
            return ResponseEntity.ok(result);
        } else {
            return ResponseEntity.badRequest().body(result);
        }
    }

    /**
     * 获取已索引的文档列表
     * 
     * @return 文档列表
     */
    @GetMapping
    public ResponseEntity<Map<String, Object>> getDocumentList() {
        log.info("获取文档列表");
        
        Map<String, Object> result = documentService.getDocumentList();
        
        if (Boolean.TRUE.equals(result.get("success"))) {
            return ResponseEntity.ok(result);
        } else {
            return ResponseEntity.badRequest().body(result);
        }
    }

    /**
     * 删除指定来源的文档
     * 
     * @param source 文档来源（文件名）
     * @return 删除结果
     */
    @DeleteMapping("/{source}")
    public ResponseEntity<Map<String, Object>> deleteDocument(@PathVariable String source) {
        log.info("删除文档: {}", source);
        
        Map<String, Object> result = documentService.deleteDocument(source);
        
        if (Boolean.TRUE.equals(result.get("success"))) {
            return ResponseEntity.ok(result);
        } else {
            return ResponseEntity.badRequest().body(result);
        }
    }
}
