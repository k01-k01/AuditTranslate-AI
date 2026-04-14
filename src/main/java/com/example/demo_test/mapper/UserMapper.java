package com.example.demo_test.mapper;

import com.example.demo_test.entity.User;
import org.apache.ibatis.annotations.Mapper;

@Mapper
public interface UserMapper {
    User findByUsername(String username);
    User findById(Long id);
    void insert(User user);
    int countByUsername(String username);
}
