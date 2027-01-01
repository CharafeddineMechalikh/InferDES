class ModelInputForGPUBuilder:
    limit = 8192
    def _use_captured_graph(self, batch_size, decode_only, max_decode_seq_len, max_encoder_seq_len=0):
        return decode_only and max_decode_seq_len <= self.limit
