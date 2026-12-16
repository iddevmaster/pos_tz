-- บันทึกการส่งยอดเงินสดไป Ecount แยกรายการ (Item code) สำหรับปุ่ม "ส่งรายการนี้" ในหน้า transfer-data/daily-sales
CREATE TABLE IF NOT EXISTS `app_transfer_data_item_log` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `module` varchar(12) NOT NULL,
  `sale_date` date NOT NULL,
  `rpi_code` varchar(128) NOT NULL,
  `amount` double NOT NULL,
  `sent_at` datetime(6) NOT NULL,
  `sent_by_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_transfer_data_item_log` (`module`, `sale_date`, `rpi_code`),
  KEY `app_transfer_data_item_log_sent_by_id_fk_auth_user_id` (`sent_by_id`),
  CONSTRAINT `app_transfer_data_item_log_sent_by_id_fk_auth_user_id`
    FOREIGN KEY (`sent_by_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=tis620;
