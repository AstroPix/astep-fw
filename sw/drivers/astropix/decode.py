import pandas as pd
import logging
import binascii

logger = logging.getLogger(__name__)


class Decode:

    def gray_to_dec(self, gray: int) -> int:
        """
        Decode Gray code to decimal

        :param gray: Gray code

        :returns: Decoded decimal
        """
        bits = gray >> 1
        while bits:
            gray ^= bits
            bits >>= 1
        return gray

    def prepare_readout(self, readout: bytearray) -> list:
        list_hits = []
        b = 0
        packet_len = 0
        while b < len(readout):
            packet_len = int(readout[b])
            if packet_len > 16:
                logger.debug("Probably didn't find a hit here - go to next byte")
                b += 1
            else:  # got a hit
                list_hits.append(readout[b:b+packet_len+1])
                logger.debug("found hit %s", binascii.hexlify(readout[b:b+packet_len+1]))
                b += packet_len+1
        return list_hits, packet_len

    def decode_readout(self, logger, readout: bytearray, i: int, sample_clock_period_ns: int = 10, printer: bool = True) -> pd.DataFrame:

        list_hits = []
        hit_list = []

        list_hits, packet_len = self.prepare_readout(readout)

        #decode hit contents
        for hit in list_hits:
            # Generates the values from the bitstream
            try:
                pack_len  = int(hit[0])
                layer       = int(hit[1])
                id          = int(hit[2]) >> 3
                payload     = int(hit[2]) & 0b111
                location    = int(hit[3])  & 0b111111
                col         = 1 if (int(hit[3]) >> 7) & 1 else 0
                timestamp   = int(hit[4])
                tot_msb     = int(hit[5]) & 0b1111
                tot_lsb     = int(hit[6])
                tot_total   = (tot_msb << 8) + tot_lsb
                tot_us      = (tot_total * sample_clock_period_ns)/1000.0
                fpga_ts     = int.from_bytes(hit[7:11], 'big')
            except IndexError:  # hit cut off at end of stream
                pack_len, layer, id, payload, location, col = -1, -1, -1, -1, -1, -1
                timestamp, tot_msb, tot_lsb, tot_total = -1, -1, -1, -1
                tot_us, fpga_ts = -1, -1

            # print decoded info in terminal if desiered
            if printer:
                try:
                    print(
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Location: {location}\tRow/Col: {'Col' if col else 'Row'}\t"
                        f"TS: {timestamp}\t"
                        f"ToT: MSB: {tot_msb}\tLSB: {tot_lsb} Total: {tot_total} ({tot_us} us) \n"
                        f"FPGA TS: {fpga_ts}\n"
                    )
                except IndexError:
                    print(f"HIT TOO SHORT TO BE DECODED - {binascii.hexlify(hit)}")
                except UnboundLocalError:
                    print(
                        f"Hit could not be decoded - likely missing a header\n\n"
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Location: {location}\tRow/Col: {'Col' if col else 'Row'}\t"
                        f"TS: {timestamp}\t"
                        f"ToT: MSB: {tot_msb}\tLSB: {tot_lsb} \n"
                    )

            # hits are sored in dictionary form
            hits = {
                'readout': i,
                'layer': layer,
                'chipID': id,
                'payload': payload,
                'location': location,
                'isCol': (True if col else False),
                'timestamp': timestamp,
                'tot_msb': tot_msb,
                'tot_lsb': tot_lsb,
                'tot_total': tot_total,
                'tot_us': tot_us,
                'fpga_ts': fpga_ts
            }
            hit_list.append(hits)

        # Much simpler to convert to df in the return statement vs df.concat
        return pd.DataFrame(hit_list)

    def decode_readout_v4(self, logger, readout: bytearray, i: int, sample_clock_period_ns: int = 25, printer: bool = True, use_negedge_ts: bool = True) -> pd.DataFrame:
        """
        Decode 8byte Frames from AstroPix 4

        :param list_hists: List with all hits

        :returns: Dataframe with decoded hits
        """

        #list_hits = []
        hit_list = []

        list_hits, packet_len = self.prepare_readout(readout)

        for hit in list_hits:
            try:
                pack_len    = int(hit[0])
                layer       = int(hit[1])
                id          = int(hit[2]) >> 3
                payload     = int(hit[2]) & 0b111
                row         = int(hit[3]) >> 3
                col         = ((int(hit[3]) & 0b111) << 2) + (int(hit[4]) >> 6)
                tsneg1      = (int(hit[4]) >> 5) & 0b1
                ts1         = ((int(hit[4]) & 0b11111) << 9) + (int(hit[5]) << 1) + (int(hit[6]) >> 7)
                tsfine1     = (int(hit[6]) >> 4) & 0b111
                tstdc1      = ((int(hit[6]) & 0b1111) << 1) + (int(hit[7]) >> 7)

                tsneg2      = (int(hit[7]) >> 6) & 0b1
                ts2         = ((int(hit[7]) & 0b111111) << 8) + int(hit[8])
                tsfine2     = (int(hit[9]) >> 5) & 0b111
                tstdc2      = int(hit[9]) & 0b11111

                ts1_dec = self.gray_to_dec((ts1 << 3) + tsfine1) << 1 | (tsneg1 & use_negedge_ts)
                ts2_dec = self.gray_to_dec((ts2 << 3) + tsfine2) << 1 | (tsneg2 & use_negedge_ts)

                if ts2_dec > ts1_dec:
                    tot_total = ts2_dec - ts1_dec
                else:
                    tot_total = 2**18 - 1 + ts2_dec - ts1_dec
                tot_us      = (tot_total * sample_clock_period_ns)/2.0/1000.0
                fpga_ts     = int.from_bytes(hit[10:14], 'big')
                print(bin(fpga_ts))
            except IndexError:  # hit cut off at end of stream
                pack_len, layer, id, payload, col, row = -1, -1, -1, -1, -1, -1
                ts1, ts2, tsfine1, tsfine2, tsneg1, tsneg2, tstdc1, tstdc2, ts1_dec, ts2_dec, tot_total = -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1
                tot_us, fpga_ts = -1, -1

            # print decoded info in terminal if desiered
            if printer:
                try:
                    print(
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Row: {row}\t"
                        f"Col: {col}\t"
                        f"TS1: {ts1_dec}\t"
                        f"TS2: {ts2_dec}\t"
                        f"Total: {tot_total} ({tot_us} us) \n"
                        f"FPGA TS: {fpga_ts}\n"
                    )
                except IndexError:
                    print(f"HIT TOO SHORT TO BE DECODED - {binascii.hexlify(hit)}")
                except UnboundLocalError:
                    print(
                        f"Hit could not be decoded - likely missing a header\n\n"
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Row: {row}\t"
                        f"Col: {col}\t"
                        f"TS1: {ts1_dec}\t"
                        f"TS2: {ts2_dec}\t"
                        f"Total: {tot_total} ({tot_us} us) \n"
                        f"FPGA TS: {fpga_ts}\n"
                    )

            # hits are sored in dictionary form
            hits = {
                'readout': i,
                'layer': layer,
                'chipID': id,
                'payload': payload,
                'row': row,
                'col': col,
                'ts1': ts1,
                'ts2': ts2,
                'ts1_fine': tsfine1,
                'ts2_fine': tsfine2,
                'ts1_neg': tsneg1,
                'ts2_neg': tsneg2,
                'ts1_tdc': tstdc1,
                'ts2_tdc': tstdc2,
                'ts1_dec': ts1_dec,
                'ts2_dec': ts2_dec,
                'tot_total': tot_total,
                'tot_us': tot_us,
                'fpga_ts': fpga_ts
            }
            hit_list.append(hits)

        # Much simpler to convert to df in the return statement vs df.concat
        return pd.DataFrame(hit_list)

    def decode_readout_v5(self, logger, readout: bytearray, i: int, sample_clock_period_ns: int = 50, printer: bool = True) -> pd.DataFrame:
        """
        Decode 8byte Frames from AstroPix 5

        Hit packet: 1 byte header followed by a 7 byte payload, transmitted MSB first:
        Header, Row[5:0], Col[5:0], TS1[16:0], NegTS1, TS1 TDC[4:0],
        TS2[14:0], NegTS2, TS2 TDC[4:0]

        Only the lower 15 bits of the trailing edge timestamp TS2 are transmitted,
        so the ToT is reconstructed modulo 2**15.

        :param sample_clock_period_ns: timestamp clock period in ns (default 50 ns = 20 MHz)
        :returns: Dataframe with decoded hits
        """
        hit_list = []

        list_hits, packet_len = self.prepare_readout(readout)

        for hit in list_hits:
            try:
                pack_len    = int(hit[0])
                layer       = int(hit[1])
                id          = int(hit[2]) >> 3
                payload     = int(hit[2]) & 0b111

                # 7 payload bytes (56 bit), fields packed MSB first
                b3, b4, b5, b6, b7, b8, b9 = (int(hit[j]) for j in range(3, 10))

                row         = b3 >> 2
                col         = ((b3 & 0b11) << 4) + (b4 >> 4)
                ts1         = ((b4 & 0b1111) << 13) + (b5 << 5) + (b6 >> 3)
                tsneg1      = (b6 >> 2) & 0b1
                tstdc1      = ((b6 & 0b11) << 3) + (b7 >> 5)
                ts2         = ((b7 & 0b11111) << 10) + (b8 << 2) + (b9 >> 6)
                tsneg2      = (b9 >> 5) & 0b1
                tstdc2      = b9 & 0b11111

                ts1_dec     = ts1
                tot_total   = (ts2 - (ts1_dec & 0x7FFF)) % 2**15
                ts2_dec     = ts1_dec + tot_total
                toa_us      = (ts1_dec * sample_clock_period_ns)/1000.0
                tot_us      = (tot_total * sample_clock_period_ns)/1000.0
                fpga_ts     = int.from_bytes(hit[10:14], 'big')
            except IndexError:  # hit cut off at end of stream
                pack_len, layer, id, payload, row, col = -1, -1, -1, -1, -1, -1
                ts1, ts2, tsneg1, tsneg2, tstdc1, tstdc2, ts1_dec, ts2_dec, tot_total = -1, -1, -1, -1, -1, -1, -1, -1, -1
                toa_us, tot_us, fpga_ts = -1, -1, -1

            # print decoded info in terminal if desiered
            if printer:
                try:
                    print(
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Row: {row}\t"
                        f"Col: {col}\t"
                        f"TS1: {ts1_dec}\tToA: {toa_us} us\n"
                        f"TS2: {ts2_dec}\tTotal: {tot_total} ({tot_us} us)\n"
                        f"TS1 TDC: {tstdc1}\tTS2 TDC: {tstdc2}\t"
                        f"NegTS1: {tsneg1}\tNegTS2: {tsneg2}\n"
                        f"FPGA TS: {fpga_ts}\n"
                    )
                except IndexError:
                    print(f"HIT TOO SHORT TO BE DECODED - {binascii.hexlify(hit)}")
                except UnboundLocalError:
                    print(
                        f"Hit could not be decoded - likely missing a header\n\n"
                        f"{i} Packet len: {pack_len}\t Layer ID: {layer}\n"
                        f"ChipId: {id}\tPayload: {payload}\t"
                        f"Row: {row}\t"
                        f"Col: {col}\t"
                    )

            # hits are sored in dictionary form
            hits = {
                'readout': i,
                'layer': layer,
                'chipID': id,
                'payload': payload,
                'row': row,
                'col': col,
                'ts1': ts1,
                'ts2': ts2,
                'ts1_neg': tsneg1,
                'ts2_neg': tsneg2,
                'ts1_tdc': tstdc1,
                'ts2_tdc': tstdc2,
                'ts1_dec': ts1_dec,
                'ts2_dec': ts2_dec,
                'tot_total': tot_total,
                'tot_us': tot_us,
                'toa_us': toa_us,
                'fpga_ts': fpga_ts
            }
            hit_list.append(hits)

        # Much simpler to convert to df in the return statement vs df.concat
        return pd.DataFrame(hit_list)
