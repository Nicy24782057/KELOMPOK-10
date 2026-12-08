"""Perhitungan kepadatan dalam kendaraan per kilometer per lajur."""

from math import isfinite

from .penghitungan_roi import alasan_geometri_tidak_sah


def hitung_kepadatan(jumlah, panjang_m, lajur):
    """Kembalikan (kepadatan, alasan). Data sah tanpa kendaraan bernilai 0."""
    if type(jumlah) is not int or jumlah < 0:
        return None, "jumlah_kendaraan_tidak_sah"
    alasan = alasan_geometri_tidak_sah(panjang_m, lajur)
    if alasan:
        return None, alasan
    try:
        kepadatan = (1000 * jumlah / lajur) / panjang_m
    except OverflowError:
        return None, "kepadatan_di_luar_rentang"
    if not isfinite(kepadatan):
        return None, "kepadatan_di_luar_rentang"
    return kepadatan, None
